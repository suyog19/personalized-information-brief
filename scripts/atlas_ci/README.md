# Dated Atlas scope replay proposal

The October 10 closure verifier and its workflow are themselves frozen evidence.
Its BASE-to-worktree add-only check correctly describes the closure submission.
Running that check over every later provider branch rejects Microsoft changes
already merged to main. Widening its allowlist or refreshing its manifest would
rewrite historical evidence.

The new verifier checks every original hash against **today's checkout**, anchoring
the manifest itself to immutable capture commit
`6a440cbcfb013819e1ab09aae9bcac97c3afcaef`. It then runs the exact original verifier,
including source/contract/link and add-only scope assertions, in an owned temporary
detached worktree at that capture commit. No original assertion is removed, patched
or intercepted. Current evidence mutation, deletion and manifest rehashing still
fail. Later provider work does not get assessed as part of the dated submission.

The additive `Atlas immutable evidence checks` workflow demonstrates this solution.
The old workflow stays byte-identical and may still fail when its existing trigger
matches. **Migration is not performed:** disabling the dated workflow's automatic
execution and replacing any required-check registration requires a separately
authorized repository settings change. Do not hide or mark the old check successful.
No original artifact, .gitattributes, manifest, verifier or workflow is changed.

This is a CI interpretation correction, not a relaxation of artifact integrity or
production boundaries. Foundation checks remain responsible for current production
tests. Each provider's own verifier checks its new evidence independently.

```powershell
python scripts/atlas_ci/verify.py
python -m unittest discover -s scripts/atlas_ci -v
python -m ruff check scripts/atlas_ci
python -m ruff format --check scripts/atlas_ci
python -m mypy --config-file scripts/atlas_ci/mypy.ini scripts/atlas_ci
```

Full Git history is required; no network/provider operation occurs during replay.
Temporary worktree creation/deletion targets a fresh locally owned directory only.
