---
name: pib-snapshot-manager
description: Curate PIB local academic-demo snapshot drafts and immutable releases with the repository's offline Python CLI. Use for snapshot metadata/content registration, listing, validation, retirement and release preparation; not web acquisition or source-rights approval.
---

Use Python 3.11 from the repository root. Run `python scripts/pib_snapshot.py --help`
before a new operation. The CLI implements integrity checks; prose instructions
are not the enforcement boundary.

- Register supplied local UTF-8 text with `--root LIBRARY create --metadata META.json --content TEXT.txt`.
  Metadata follows `SnapshotDocument` in `src/pib/snapshots.py`. Describe provenance,
  dates, licence/processing/display/retention limits truthfully. Captured originals
  and excerpts require actual original/capture provenance; synthetic sources must
  identify their authorship and fixture status.
- Use `list --query TEXT`, `read --id VERSION`, or `read --release DIGEST` to inspect
  metadata. No autonomous source acquisition is included.
- `update --metadata META.json [--content TEXT.txt]` edits drafts only. Create a new
  version with `supersedes` when content/metadata is already frozen.
- `delete --id VERSION` retires future membership; it neither revokes existing
  permits nor erases frozen assets or Git history. Stop for the existing reviewed
  rights/privacy remediation procedure if actual erasure is required.
- After explicit source review, `freeze --ids VERSION ...` content-addresses a
  release. Run `validate --release DIGEST` with the permitted assets present.
- Developer-only `activate-release --release DIGEST --expected OLD_DIGEST` selects
  a validated release for future runs. It grants no operational rights. This is
  outside the normal demo journey; the bundled preapproved pilot is prepared by
  ordinary clean Academic Demo startup automatically.

Do not load scenarios/rubrics/expected answers into inference or route queries by
topic. Keep restricted assets and private run receipts out of Git. Never call a
model/provider, edit a running installation, reset retained state or activate new
source permissions under this skill without the task's explicit authorization.
