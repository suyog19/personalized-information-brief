# Runtime integration entry point

The separate backend scaffold has been consolidated with the edge and infrastructure
drafts. [OPERATIONS.md](OPERATIONS.md) is the current cloud-only runbook;
[README.md](README.md) describes scope and remaining deployment gates.

Original PR #158 history remains preserved. Its storage/identity/funding refusals
remain binding. A deployment is not implied by local packaging tests. In particular,
current main lacks the approved #143 browser integration, so the production cloud
entrypoint refuses startup. Use only the documented disposable TEST substitute
until the coordinated PIB #155 / Platform #763 compatibility gate is satisfied.
