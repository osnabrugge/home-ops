# Rendering a HelmRelease with flate

When a chart version or a HelmRelease's values change, render the
HelmRelease with this repository's values, from the repository root, with
the namespace's directory as the path.

With git history, diff it against the base, which flate renders from that
revision's Git objects:

```sh
flate diff hr <name> --base origin/main --path kubernetes/apps/<namespace> --no-progress -o diff
```

Without history, as in kritika's checkout, build the head alone:

```sh
flate build hr <name> --path kubernetes/apps/<namespace> --no-progress
```

A HelmRelease whose Kustomization depends on one in another namespace is
reported as blocked there; render it from the whole tree instead, which
takes several times the memory:

```sh
flate build hr <name> -n <namespace> --path kubernetes/apps --no-progress
```

A named render selects the HelmRelease and the inputs it needs. flate
does not render the other HelmReleases in the namespace, and the exit
status covers only that selection. Only a failure the change caused is a
finding on the changed line: a value the chart's schema rejects, a
template that errors on this repository's values. A failed input the
change does not touch, or a source flate failed to fetch, says nothing
about the change.

App-scoped `ExternalArtifact`s are generated outside the namespace tree.
If flate finds no matching HelmRelease, do not count that as a successful
render. First render the selected Kustomization with `flux build
kustomization <name> --namespace <namespace> --path <app path>
--kustomization-file <ks.yaml> --dry-run` into a private input directory,
then pass that directory to flate. For a diff, generate the two inputs
independently from their respective worktrees and use `--path-orig`;
never resolve both sides against the candidate. Include referenced
`valuesFrom` objects and relevant parent patches, or state those omissions.

A render that succeeds is an offline approximation of what the cluster
applies: CRDs and Secrets are left out, patches Flux applies from a parent
Kustomization are not, and templates that branch on Kubernetes
capabilities see flate's bundled version, not the cluster's. Within that,
take the label values, resource names and ports the search for dependents
needs from the render rather than from a reading of the template.
When the whole output is too long, narrow a build with
`--only-kinds <kind>` or filter the rendered YAML. Where only the head
renders, what the base produced is read upstream, or from the names this
repository already refers to.

Do not raise worker limits or request production access to hide an offline
rendering constraint. Record exactly what failed or remained unverified.

Some charts create resources through a runtime Job rather than Helm templates.
VictoriaMetrics' sync-job fetches and emits default rules and dashboards:
rendering its Job and ConfigMap does not verify the generated payloads. Inspect
the exact image/config, pin its source inputs and use its `OUTPUT` generation
mode without Kubernetes access before comparing those resources. Flatten named
Kubernetes Lists when inventorying the output; do not activate pruning or
owner-reference adoption merely to inspect a proposed change.
