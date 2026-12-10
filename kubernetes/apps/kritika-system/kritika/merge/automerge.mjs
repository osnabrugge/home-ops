import { createHash, sign } from "node:crypto";
import { readFile } from "node:fs/promises";
import { createRequire } from "node:module";
import { lookup } from "node:dns/promises";

const REPO = "osnabrugge/home-ops";
const BOT = "apple-cart-bot[bot]";
const API = "https://api.github.com";
const CODE_PATH = "kubernetes/apps/kritika-system/kritika/merge/automerge.mjs";
const MANUAL =
  /^kubernetes\/apps\/(?:(?:auth|cert-manager|database|kopiur-system|kritika-system|kube-system|rook-ceph|storage|system-upgrade)\/|network\/(?:envoy-gateway|cloudflare-dns|unbound-dns|cloudflare-tunnel)\/)/;

export function holdPull(pr) {
  const labels = pr.labels?.map((label) => label.name);
  if (
    pr.state !== "open" ||
    pr.draft !== false ||
    pr.user?.login !== BOT ||
    pr.user?.type !== "Bot" ||
    pr.head?.repo?.full_name !== REPO ||
    pr.base?.repo?.full_name !== REPO ||
    pr.base?.ref !== "main" ||
    !pr.head?.ref?.startsWith("renovate/") ||
    !/^[a-f0-9]{40}$/.test(pr.head?.sha)
  )
    return "not an open, trusted same-repository Renovate pull";
  if (
    !labels?.some((label) => ["type/patch", "type/digest"].includes(label)) ||
    labels.some((label) =>
      ["type/major", "type/minor", "no-automerge", "do-not-merge", "hold"].includes(label),
    )
  )
    return "outside the patch/digest cohort or explicitly held";
  return null;
}

function pin(line) {
  const match =
    /^(\s*(?:-\s*)?(?:tag|version|image|digest|reference):\s+)(["']?)([A-Za-z0-9_./:@+-]+)\2(\s*(?:#.*)?)$/.exec(
      line,
    );
  return match && { value: match[3], shape: match[1] + match[2] + "\0" + match[2] + match[4] };
}

function safePin(before, after) {
  if (!before || !after || before.shape !== after.shape || before.value === after.value)
    return false;
  const digest = /@?sha256:[a-f0-9]{64}$/;
  if (digest.test(before.value) !== digest.test(after.value)) return false;
  const oldCore = before.value.replace(digest, "");
  const newCore = after.value.replace(digest, "");
  if (oldCore === newCore) return digest.test(before.value) && digest.test(after.value);
  const version = /^(.*?v?\d+\.\d+\.)(\d+)([-+][A-Za-z0-9.-]+)?$/;
  const oldVersion = version.exec(oldCore);
  const newVersion = version.exec(newCore);
  return Boolean(
    oldVersion &&
    newVersion &&
    oldVersion[1] === newVersion[1] &&
    oldVersion[3] === newVersion[3] &&
    Number(newVersion[2]) > Number(oldVersion[2]),
  );
}

export function holdFiles(pr, files) {
  if (!Array.isArray(files) || files.length === 0 || files.length !== pr.changed_files)
    return "missing or incomplete changed-file evidence";
  for (const file of files) {
    if (
      file.status !== "modified" ||
      MANUAL.test(file.filename) ||
      !/^kubernetes\/apps\/[^/]+\/[^/]+\/.+\/(?:helmrelease|mcpserver)\.yaml$/.test(
        file.filename,
      ) ||
      /\/(?:database|identity|migrations|backups?)\//.test(file.filename) ||
      typeof file.patch !== "string"
    )
      return "protected path, resource change or missing patch: " + file.filename;
    const lines = file.patch.split("\n");
    const removed = lines
      .filter((line) => line.startsWith("-") && !line.startsWith("---"))
      .map((line) => line.slice(1));
    const added = lines
      .filter((line) => line.startsWith("+") && !line.startsWith("+++"))
      .map((line) => line.slice(1));
    if (
      removed.length === 0 ||
      removed.length !== file.deletions ||
      added.length !== file.additions ||
      removed.length !== added.length ||
      removed.some((line, index) => !safePin(pin(line), pin(added[index])))
    )
      return "not exclusively same-tag digest or same-minor patch pins: " + file.filename;
  }
  return null;
}

export function holdReview(pr, pull, detail, files) {
  const r = detail?.review;
  const a = detail?.agentRun;
  const runner = detail?.runnerRun;
  if (
    pull?.job !== null ||
    pull.pull?.paused !== false ||
    pull.pull.headSha !== pr.head.sha ||
    pull.pull.lastReview?.id !== r?.id ||
    r?.headSha !== pr.head.sha ||
    r?.pull?.repository !== REPO ||
    r?.pull?.number !== pr.number ||
    r?.status !== "completed" ||
    r.scope !== "full" ||
    r.partial !== false ||
    r.error !== "" ||
    r.skipReason !== "" ||
    r.pullState !== "open" ||
    r.pullMerged !== false ||
    r.replacedByReviewId !== null ||
    r.cancelRequestedAt !== null ||
    !Number.isFinite(Date.parse(r.finishedAt)) ||
    (r.unpricedCalls !== undefined && r.unpricedCalls !== 0) ||
    r.costUsd !== 0
  )
    return "review is absent, stale, superseded, incomplete or not a fresh full review";
  if (
    runner?.phase !== "done" ||
    runner.exitCode !== 0 ||
    runner.deadlineExceeded !== false ||
    runner.error !== "" ||
    a?.stopReason !== "submitted" ||
    a.error !== "" ||
    (a.forcedBy !== undefined && a.forcedBy !== "") ||
    (a.unpricedSteps !== undefined && a.unpricedSteps !== 0) ||
    a.continuedFrom !== null ||
    a.commandErrorCount !== 0 ||
    !Number.isInteger(a.sourceCount) ||
    a.sourceCount < 1 ||
    !Array.isArray(a.parts) ||
    a.parts.some(
      (part) =>
        part.shapeKnown !== true ||
        part.stop !== "submitted" ||
        part.error !== "" ||
        (part.forcedBy !== undefined && part.forcedBy !== "") ||
        part.reusedFrom,
    )
  )
    return "runner/agent/part did not finish cleanly and unforced";
  const paths = detail.contextPack?.changedPaths;
  if (
    detail.contextPack?.headSha !== pr.head.sha ||
    !Array.isArray(paths) ||
    paths.length !== files.length ||
    files.some((file) => !paths.includes(file.filename)) ||
    (a.parts.length > 0 &&
      !a.parts.some((part) => part.full === true) &&
      files.some((file) => !a.parts.some((part) => part.paths?.includes(file.filename))))
  )
    return "review does not demonstrate coverage of every changed path";
  if (!Array.isArray(detail.findings) || detail.findings.length !== 0)
    return "review has findings or missing finding evidence";
  const confidence = r.confidence;
  if (confidence?.score !== 5 || !["low", "medium"].includes(confidence.risk))
    return "missing 5/5 passing confidence with low/medium risk";
  return null;
}

export function holdChecks(pr, review, checks, status, runs, reviews) {
  if (
    !Array.isArray(checks?.check_runs) ||
    checks.total_count !== checks.check_runs.length ||
    !checks.check_runs.some(
      (check) =>
        check.name === "Build Success" &&
        check.app?.slug === "github-actions" &&
        check.head_sha === pr.head.sha &&
        check.status === "completed" &&
        check.conclusion === "success",
    ) ||
    checks.check_runs.some(
      (check) =>
        check.status !== "completed" ||
        !["success", "neutral", "skipped"].includes(check.conclusion),
    )
  )
    return "CI checks are missing, pending or unsuccessful";
  const ci = runs?.workflow_runs?.[0];
  if (
    ci?.path !== ".github/workflows/ci.yaml" ||
    ci.event !== "pull_request" ||
    ci.head_sha !== pr.head.sha ||
    ci.head_repository?.full_name !== REPO ||
    ci.status !== "completed" ||
    ci.conclusion !== "success" ||
    !ci.pull_requests?.some((pull) => pull.number === pr.number)
  )
    return "latest real CI workflow did not succeed for this PR head";
  const nativeStatus = status?.statuses?.find((item) => item.context === "Kritika / Review");
  if (
    status?.state !== "success" ||
    status.total_count !== status.statuses?.length ||
    !nativeStatus ||
    nativeStatus.state !== "success" ||
    !Number.isFinite(Date.parse(nativeStatus.updated_at)) ||
    Date.parse(nativeStatus.updated_at) < Date.parse(review.createdAt)
  )
    return "current Kritika publication or another commit status is not passing";
  if (!Array.isArray(reviews)) return "missing human-review evidence";
  const decisions = new Map();
  for (const item of reviews) {
    if (["APPROVED", "CHANGES_REQUESTED", "DISMISSED"].includes(item.state))
      decisions.set(item.user?.login, item.state);
  }
  return [...decisions.values()].includes("CHANGES_REQUESTED")
    ? "a reviewer has requested changes"
    : null;
}

export function holdCalls(evidence, steps) {
  if (
    !Number.isInteger(steps) ||
    steps < 1 ||
    !Number.isInteger(evidence?.count) ||
    evidence.count <= evidence.agentCalls ||
    evidence.agentCalls !== steps ||
    evidence.retained !== true
  )
    return "missing complete retained review/scoring call evidence";
  if (
    evidence.errors !== 0 ||
    evidence.truncated !== 0 ||
    evidence.unpriced !== 0 ||
    evidence.costUsd !== 0 ||
    evidence.toolFailures !== 0
  )
    return "a model/tool call failed, was truncated or was not confirmed free";
  return null;
}

export function holdHealth(endpoints, now = Date.now()) {
  if (!Array.isArray(endpoints) || endpoints.length === 0) return "missing health evidence";
  return endpoints.some((endpoint) => {
    const result = endpoint.results?.at(-1);
    const age = now - Date.parse(result?.timestamp);
    return result?.success !== true || !Number.isFinite(age) || age < -60000 || age > 600000;
  })
    ? "an endpoint is unhealthy or its last result is stale"
    : null;
}

async function request(url, token, method = "GET", body) {
  const response = await fetch(url, {
    method,
    headers: {
      Accept: "application/json",
      ...(token ? { Authorization: "Bearer " + token } : {}),
      ...(url.startsWith(API + "/") ? { "X-GitHub-Api-Version": "2022-11-28" } : {}),
      ...(body === undefined ? {} : { "Content-Type": "application/json" }),
    },
    body: body === undefined ? undefined : JSON.stringify(body),
    signal: AbortSignal.timeout(20000),
    redirect: "error",
  });
  if (!response.ok)
    throw new Error(method + " " + new URL(url).pathname + " returned HTTP " + response.status);
  const chunks = [];
  let length = 0;
  for await (const chunk of response.body) {
    length += chunk.length;
    if (length > 8 * 1024 * 1024) throw new Error("API evidence exceeded the 8MiB limit");
    chunks.push(chunk);
  }
  return JSON.parse(Buffer.concat(chunks).toString("utf8"));
}

async function pages(github, path) {
  const output = [];
  for (let page = 1; page <= 10; page++) {
    const items = await github(
      path + (path.includes("?") ? "&" : "?") + "per_page=100&page=" + page,
    );
    if (!Array.isArray(items)) throw new Error("Expected a complete API list");
    output.push(...items);
    if (items.length < 100) return output;
  }
  throw new Error("API pagination exceeded the safety limit");
}

export async function mergeHead(github, native, pr, reviewId, files, dryRun = false) {
  const fresh = await github("/repos/" + REPO + "/pulls/" + pr.number);
  const record = await native(pr.number);
  const pull = record?.pull;
  if (
    holdPull(fresh) ||
    fresh.mergeable !== true ||
    fresh.mergeable_state !== "clean" ||
    fresh.head.sha !== pr.head.sha ||
    fresh.base.sha !== pr.base.sha ||
    !pull ||
    pull.job !== null ||
    pull.pull.paused !== false ||
    pull.pull.headSha !== pr.head.sha ||
    pull.pull.lastReview?.id !== reviewId ||
    holdReview(fresh, pull, record.detail, files) ||
    holdCalls(record.detail?.modelEvidence, record.detail?.agentRun?.steps)
  )
    throw new Error("PR or review changed before merge; refusing the write");
  if (dryRun) return { dryRun: true };
  const result = await github("/repos/" + REPO + "/pulls/" + pr.number + "/merge", "PUT", {
    sha: pr.head.sha,
    merge_method: "squash",
    commit_message:
      "Gated by Kritika review " +
      reviewId +
      " for " +
      pr.head.sha +
      ".\n\nCo-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>",
  });
  if (result.merged !== true) throw new Error("GitHub did not confirm the merge");
  return result;
}

async function main() {
  const required = [
    "AUTOMERGE_DRY_RUN",
    "PGPASSWORD",
    "KRITIKA_GITHUB_CLIENT_ID",
    "KRITIKA_GITHUB_PRIVATE_KEY",
  ];
  if (required.some((key) => !process.env[key]))
    throw new Error("Missing required merge-guard configuration");
  if (!["true", "false"].includes(process.env.AUTOMERGE_DRY_RUN))
    throw new Error("AUTOMERGE_DRY_RUN must be true or false");
  const dryRun = process.env.AUTOMERGE_DRY_RUN === "true";
  const now = Math.floor(Date.now() / 1000);
  const header = Buffer.from(JSON.stringify({ alg: "RS256", typ: "JWT" })).toString("base64url");
  const claims = Buffer.from(
    JSON.stringify({ iat: now - 60, exp: now + 540, iss: process.env.KRITIKA_GITHUB_CLIENT_ID }),
  ).toString("base64url");
  const input = header + "." + claims;
  const jwt =
    input +
    "." +
    sign("RSA-SHA256", Buffer.from(input), process.env.KRITIKA_GITHUB_PRIVATE_KEY).toString(
      "base64url",
    );
  const installation = await request(API + "/repos/" + REPO + "/installation", jwt);
  const access = await request(
    API + "/app/installations/" + installation.id + "/access_tokens",
    jwt,
    "POST",
    {
      repositories: ["home-ops"],
      permissions: {
        contents: dryRun ? "read" : "write",
        pull_requests: dryRun ? "read" : "write",
        checks: "read",
        statuses: "read",
        actions: "read",
      },
    },
  );
  const github = (path, method, body) => request(API + path, access.token, method, body);
  const health = await request(
    "http://gatus-sidecar.observability.svc.cluster.local:8080/api/v1/endpoints/statuses",
  );
  if (!Array.isArray(health) || health.length === 0) throw new Error("Missing health evidence");
  const healthReason = holdHealth(health);
  if (healthReason) {
    console.log("HOLD all merges: " + healthReason);
    return;
  }
  const code = await readFile(new URL(import.meta.url));
  const blob = createHash("sha1")
    .update("blob " + code.length + "\0")
    .update(code)
    .digest("hex");
  const published = await github("/repos/" + REPO + "/contents/" + CODE_PATH + "?ref=main");
  if (published.sha !== blob) throw new Error("Running merge policy does not match main");
  const { Client } = createRequire("/deps/package.json")("pg");
  // pg otherwise overwrites the canonical TLS identity with the headless service name.
  const { address } = await lookup("kritika-db-direct.kritika-system.svc.cluster.local");
  const database = new Client({
    host: address,
    port: 5432,
    database: "kritika",
    user: "kritika_merge_reader",
    password: process.env.PGPASSWORD,
    ssl: {
      ca: await readFile("/tls/ca.crt", "utf8"),
      servername: "kritika-db-rw.kritika-system.svc.cluster.local",
      rejectUnauthorized: true,
    },
    connectionTimeoutMillis: 10000,
    statement_timeout: 5000,
    options: "-c default_transaction_read_only=on",
  });
  try {
    await database.connect();
    const authority = await database.query(
      "SELECT current_user AS role, current_setting('transaction_read_only') AS readonly, " +
        "EXISTS (SELECT FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace " +
        "WHERE n.nspname='public' AND c.relkind IN ('r','p','f','m') " +
        "AND has_table_privilege(current_user, c.oid, 'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER')) AS base_privileges",
    );
    if (
      authority.rows[0]?.role !== "kritika_merge_reader" ||
      authority.rows[0].readonly !== "on" ||
      authority.rows[0].base_privileges !== false
    ) {
      throw new Error("Observer is not the expected view-only, read-only database role");
    }
    const native = async (number) => {
      const { rows } = await database.query(
        "SELECT evidence FROM public.kritika_automerge_reviews WHERE number = $1",
        [number],
      );
      if (rows.length > 1) throw new Error("Ambiguous native review metadata");
      return rows.length === 1 ? rows[0].evidence : null;
    };
    const pulls = await pages(
      github,
      "/repos/" + REPO + "/pulls?state=open&base=main&sort=created&direction=asc",
    );
    for (const candidate of pulls) {
      let reason = holdPull(candidate);
      if (reason) {
        console.log("HOLD #" + candidate.number + ": " + reason);
        continue;
      }
      const pr = await github("/repos/" + REPO + "/pulls/" + candidate.number);
      reason = holdPull(pr);
      const files = await pages(github, "/repos/" + REPO + "/pulls/" + pr.number + "/files");
      reason ||= holdFiles(pr, files);
      const record = await native(pr.number);
      const pull = record?.pull;
      const detail = record?.detail;
      const id = pull?.pull?.lastReview?.id;
      if (!reason && (!id || !/^[a-f0-9-]{36}$/.test(id))) reason = "no latest review";
      if (reason) {
        console.log("HOLD #" + pr.number + ": " + reason);
        continue;
      }
      reason = holdReview(pr, pull, detail, files);
      if (!reason) reason = holdCalls(detail.modelEvidence, detail.agentRun.steps);
      if (!reason) {
        const base = "/repos/" + REPO + "/commits/" + pr.head.sha;
        const checks = await github(base + "/check-runs?filter=latest&per_page=100");
        const status = await github(base + "/status?per_page=100");
        const runs = await github(
          "/repos/" +
            REPO +
            "/actions/workflows/ci.yaml/runs?head_sha=" +
            pr.head.sha +
            "&event=pull_request&per_page=100",
        );
        const reviews = await pages(github, "/repos/" + REPO + "/pulls/" + pr.number + "/reviews");
        reason = holdChecks(pr, detail.review, checks, status, runs, reviews);
      }
      if (reason) {
        console.log("HOLD #" + pr.number + ": " + reason);
        continue;
      }
      const result = await mergeHead(github, native, pr, id, files, dryRun);
      if (dryRun) {
        console.log(
          "ELIGIBLE #" +
            pr.number +
            ": complete/unforced, no findings, confidence 5/5, low/medium risk, CI passed; DRY RUN",
        );
        continue;
      }
      console.log(
        "MERGED #" + pr.number + " " + result.sha + ": " + pr.head.sha + " reviewed and checked",
      );
      return;
    }
    console.log(
      dryRun ? "Dry-run evaluation finished; no PRs changed." : "No eligible PR; nothing merged.",
    );
  } finally {
    await database.end();
  }
}

if (import.meta.main) {
  await main().catch((error) => {
    console.error(error.message);
    process.exitCode = 1;
  });
}
