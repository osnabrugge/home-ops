import assert from "node:assert/strict";
import test from "node:test";
import {
  holdPull,
  holdFiles,
  holdReview,
  holdChecks,
  holdCalls,
  holdHealth,
  mergeHead,
} from "./automerge.mjs";

function fixture() {
  const sha = "a".repeat(40);
  const path = "kubernetes/apps/flux-system/flux-operator/instance/helmrelease.yaml";
  const id = "11111111-1111-4111-8111-111111111111";
  return {
    pr: {
      number: 5337,
      state: "open",
      draft: false,
      changed_files: 1,
      user: { login: "apple-cart-bot[bot]", type: "Bot" },
      head: { sha, ref: "renovate/flux", repo: { full_name: "osnabrugge/home-ops" } },
      base: { sha: "b".repeat(40), ref: "main", repo: { full_name: "osnabrugge/home-ops" } },
      labels: [{ name: "type/patch" }],
      mergeable: true,
      mergeable_state: "clean",
    },
    files: [
      {
        filename: path,
        status: "modified",
        additions: 1,
        deletions: 1,
        patch: "@@ -1 +1 @@\n-      version: 2.10.1\n+      version: 2.10.2",
      },
    ],
    pull: { job: null, pull: { paused: false, headSha: sha, lastReview: { id } } },
    detail: {
      review: {
        id,
        status: "completed",
        scope: "full",
        partial: false,
        headSha: sha,
        error: "",
        skipReason: "",
        pullState: "open",
        pullMerged: false,
        newestReviewId: null,
        replacedByReviewId: null,
        cancelRequestedAt: null,
        costUsd: 0,
        createdAt: "2026-12-10T20:00:00Z",
        finishedAt: "2026-12-10T20:01:54Z",
        pull: { repository: "osnabrugge/home-ops", number: 5337 },
        confidence: { score: 5, threshold: 5, passed: true, risk: "medium" },
      },
      findings: [],
      contextPack: { headSha: sha, changedPaths: [path] },
      runnerRun: { phase: "done", exitCode: 0, deadlineExceeded: false, error: "" },
      agentRun: {
        stopReason: "submitted",
        error: "",
        steps: 3,
        continuedFrom: null,
        commandErrorCount: 0,
        sourceCount: 1,
        parts: [{ shapeKnown: true, stop: "submitted", full: true, paths: [path], error: "" }],
      },
      modelEvidence: {
        count: 4,
        agentCalls: 3,
        errors: 0,
        truncated: 0,
        unpriced: 0,
        costUsd: 0,
        toolFailures: 0,
        retained: true,
      },
    },
    checks: {
      total_count: 1,
      check_runs: [
        {
          name: "Build Success",
          app: { slug: "github-actions" },
          head_sha: sha,
          status: "completed",
          conclusion: "success",
        },
      ],
    },
    status: {
      state: "success",
      total_count: 1,
      statuses: [
        { context: "Kritika / Review", state: "success", updated_at: "2026-12-10T20:01:53Z" },
      ],
    },
    runs: {
      workflow_runs: [
        {
          path: ".github/workflows/ci.yaml",
          event: "pull_request",
          head_sha: sha,
          head_repository: { full_name: "osnabrugge/home-ops" },
          status: "completed",
          conclusion: "success",
          pull_requests: [{ number: 5337 }],
        },
      ],
    },
    reviews: [],
    health: [{ results: [{ success: true, timestamp: "2026-12-10T20:00:00Z" }] }],
  };
}

function reviewReason(f) {
  return holdReview(f.pr, f.pull, f.detail, f.files);
}

function checksReason(f) {
  return holdChecks(f.pr, f.detail.review, f.checks, f.status, f.runs, f.reviews);
}

test("a complete unforced current-head patch with real CI and score 5 is eligible", () => {
  const f = fixture();
  assert.equal(holdPull(f.pr), null);
  assert.equal(holdFiles(f.pr, f.files), null);
  assert.equal(reviewReason(f), null);
  f.detail.agentRun.parts = [];
  assert.equal(reviewReason(f), null);
  assert.equal(checksReason(f), null);
  assert.equal(holdCalls(f.detail.modelEvidence, f.detail.agentRun.steps), null);
  assert.equal(holdHealth(f.health, Date.parse("2026-12-10T20:01:00Z")), null);
});

test("forced submitted parts cannot pass even when native partial=false", () => {
  for (const forced of ["steps", "tokens", "time"]) {
    const f = fixture();
    f.detail.review.partial = false;
    f.detail.agentRun.parts.push({
      shapeKnown: true,
      stop: "submitted",
      error: "",
      forcedBy: forced,
    });
    assert.match(reviewReason(f), /unforced/);
    f.detail.agentRun.parts.pop();
    f.detail.agentRun.forcedBy = forced;
    assert.match(reviewReason(f), /unforced/);
  }
});

test("stale, unfinished, unpriced, reused or incomplete review evidence holds", () => {
  const cases = [
    (f) => {
      f.detail.review.headSha = "c".repeat(40);
    },
    (f) => {
      f.pull.job = {};
    },
    (f) => {
      f.detail.review.scope = "incremental";
    },
    (f) => {
      f.detail.runnerRun.exitCode = 1;
    },
    (f) => {
      f.detail.runnerRun.deadlineExceeded = true;
    },
    (f) => {
      f.detail.agentRun.parts[0].error = "failed";
    },
    (f) => {
      f.detail.agentRun.parts[0].stop = "cancelled";
    },
    (f) => {
      f.detail.agentRun.parts[0].reusedFrom = "old-review";
    },
    (f) => {
      f.detail.agentRun.unpricedSteps = 1;
    },
    (f) => {
      f.detail.agentRun.parts[0].shapeKnown = false;
    },
    (f) => {
      f.detail.agentRun.parts = undefined;
    },
    (f) => {
      f.detail.contextPack.changedPaths = [];
    },
    (f) => {
      f.detail.review.replacedByReviewId = "new-review";
    },
    (f) => {
      f.detail.review.partial = true;
    },
    (f) => {
      f.detail.agentRun.commandErrorCount = 1;
    },
    (f) => {
      f.detail.agentRun.sourceCount = 0;
    },
  ];
  for (const change of cases) {
    const f = fixture();
    change(f);
    assert.ok(reviewReason(f), change.toString());
  }
});

test("any finding, missing score, lower score or high risk prevents merging", () => {
  for (const change of [
    (f) => {
      f.detail.findings = [{ severity: "p2", status: "open" }];
    },
    (f) => {
      f.detail.findings = undefined;
    },
    (f) => {
      f.detail.review.confidence = null;
    },
    (f) => {
      f.detail.review.confidence.score = 4;
    },
    (f) => {
      f.detail.review.confidence.risk = "high";
    },
  ]) {
    const f = fixture();
    change(f);
    assert.ok(reviewReason(f), change.toString());
  }
});

test("missing, stale, pending or failed CI and outstanding human changes all hold", () => {
  for (const change of [
    (f) => {
      f.checks.check_runs = [];
      f.checks.total_count = 0;
    },
    (f) => {
      f.checks.check_runs[0].head_sha = "c".repeat(40);
    },
    (f) => {
      f.checks.check_runs[0].status = "in_progress";
    },
    (f) => {
      f.checks.check_runs[0].conclusion = "failure";
    },
    (f) => {
      f.checks.check_runs[0].conclusion = "skipped";
    },
    (f) => {
      f.checks.total_count = 101;
    },
    (f) => {
      f.status.statuses = [];
      f.status.total_count = 0;
    },
    (f) => {
      f.status.statuses[0].updated_at = "2026-12-09T20:00:00Z";
    },
    (f) => {
      f.runs.workflow_runs[0].path = ".github/workflows/not-ci.yaml";
    },
    (f) => {
      f.runs.workflow_runs[0].conclusion = "failure";
    },
    (f) => {
      f.runs.workflow_runs[0].head_sha = "c".repeat(40);
    },
    (f) => {
      f.reviews = [
        { user: { login: "owner" }, state: "CHANGES_REQUESTED" },
        { user: { login: "owner" }, state: "COMMENTED" },
      ];
    },
  ]) {
    const f = fixture();
    change(f);
    assert.ok(checksReason(f), change.toString());
  }
});

test("forks, humans, drafts, major/minor labels and explicit holds are ineligible", () => {
  for (const change of [
    (f) => {
      f.pr.head.repo.full_name = "someone/home-ops";
    },
    (f) => {
      f.pr.user = { login: "human", type: "User" };
    },
    (f) => {
      f.pr.draft = true;
    },
    (f) => {
      f.pr.labels.push({ name: "type/major" });
    },
    (f) => {
      f.pr.labels.push({ name: "type/minor" });
    },
    (f) => {
      f.pr.labels.push({ name: "no-automerge" });
    },
  ]) {
    const f = fixture();
    change(f);
    assert.ok(holdPull(f.pr), change.toString());
  }
});

test("only complete scalar-pin patches are allowed, never protected paths or dropped digest pins", () => {
  const f = fixture();
  const oldTag = "beta-6.4.0.41@sha256:" + "1".repeat(64);
  const newTag = "beta-6.4.0.41@sha256:" + "2".repeat(64);
  f.files[0].filename = "kubernetes/apps/network/omada-controller/app/helmrelease.yaml";
  f.files[0].patch = "-      tag: " + oldTag + "\n+      tag: " + newTag;
  assert.equal(holdFiles(f.pr, f.files), null);
  for (const change of [
    (g) => {
      g.files[0].filename = "kubernetes/apps/auth/authentik/app/helmrelease.yaml";
    },
    (g) => {
      g.files[0].filename = "kubernetes/apps/database/postgres16/app/helmrelease.yaml";
    },
    (g) => {
      g.files[0].filename = "kubernetes/apps/kritika-system/kritika/app/helmrelease.yaml";
    },
    (g) => {
      g.files[0].filename = ".github/workflows/ci.yaml";
    },
    (g) => {
      g.files[0].status = "added";
    },
    (g) => {
      g.files[0].patch = undefined;
    },
    (g) => {
      g.files[0].deletions = 2;
    },
    (g) => {
      g.files[0].patch = "-      version: 2.10.1\n+      version: 3.10.1";
    },
    (g) => {
      g.files[0].patch = "-      version: 2.10.1\n+      version: 2.10.0";
    },
    (g) => {
      g.files[0].patch = "-      version: 2.10.1\n+      allowPrivilegeEscalation: true";
    },
    (g) => {
      g.files[0].patch = "-      tag: 2.10.1@sha256:" + "1".repeat(64) + "\n+      tag: 2.10.2";
    },
  ]) {
    const g = fixture();
    change(g);
    assert.ok(holdFiles(g.pr, g.files), change.toString());
  }
});

test("missing, failed, truncated or unpriced calls and stale/unhealthy monitoring hold", () => {
  for (const change of [
    (f) => {
      f.detail.modelEvidence.count = 0;
    },
    (f) => {
      f.detail.modelEvidence.count = 3;
    },
    (f) => {
      f.detail.modelEvidence.agentCalls = 2;
    },
    (f) => {
      f.detail.modelEvidence.errors = 1;
    },
    (f) => {
      f.detail.modelEvidence.truncated = 1;
    },
    (f) => {
      f.detail.modelEvidence.unpriced = 1;
    },
    (f) => {
      f.detail.modelEvidence.toolFailures = 1;
    },
    (f) => {
      f.detail.modelEvidence.retained = false;
    },
  ]) {
    const f = fixture();
    change(f);
    assert.ok(holdCalls(f.detail.modelEvidence, f.detail.agentRun.steps), change.toString());
  }
  assert.ok(holdHealth([]));
  assert.ok(holdHealth(fixture().health, Date.parse("2026-12-10T20:11:00Z")));
  const f = fixture();
  f.health[0].results[0].success = false;
  assert.ok(holdHealth(f.health, Date.parse("2026-12-10T20:01:00Z")));
});

test("the final write pins the reviewed SHA and refuses head/base/review races", async () => {
  const f = fixture();
  const writes = [];
  const github = async (_path, method, body) => {
    if (method === "PUT") {
      writes.push(body);
      return { merged: true, sha: "merged" };
    }
    return f.pr;
  };
  const native = async () => ({ pull: f.pull, detail: f.detail });
  assert.deepEqual(await mergeHead(github, native, f.pr, f.detail.review.id, f.files, true), {
    dryRun: true,
  });
  assert.deepEqual(writes, []);
  await mergeHead(github, native, f.pr, f.detail.review.id, f.files);
  assert.equal(writes.length, 1);
  assert.equal(writes[0].sha, f.pr.head.sha);
  assert.equal(writes[0].merge_method, "squash");
  assert.ok(writes[0].commit_message.includes(f.detail.review.id));
  for (const change of [
    (g) => {
      g.pr.head.sha = "c".repeat(40);
    },
    (g) => {
      g.pr.base.sha = "d".repeat(40);
    },
    (g) => {
      g.pull.job = {};
    },
    (g) => {
      g.pull.pull.lastReview.id = "new-review";
    },
    (g) => {
      g.pr.mergeable_state = "blocked";
    },
    (g) => {
      g.detail.review.confidence.score = 4;
    },
  ]) {
    const g = fixture();
    change(g);
    let attempted = false;
    await assert.rejects(
      mergeHead(
        async (_path, method) => {
          if (method === "PUT") attempted = true;
          return g.pr;
        },
        async () => ({ pull: g.pull, detail: g.detail }),
        f.pr,
        f.detail.review.id,
        f.files,
      ),
      /refusing/,
    );
    assert.equal(attempted, false);
  }
});
