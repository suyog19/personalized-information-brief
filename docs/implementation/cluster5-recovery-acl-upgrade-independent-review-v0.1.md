# Cluster 5 ACL upgrade independent review v0.1

17 October 2026. Reviewer `/root/independent_reviewer`, separate Codex context;
no production, database, financial or test-resource changes by reviewer.

**APPROVE the narrowly scoped append-only 0035 correction. No Critical or Major
finding in the reviewed SQL/test.** This restores the already-approved lifecycle-only
execution boundary. It does not create a new IAM/retention policy or authorize
unrelated permission changes. Formal cross-boundary owner review/merge rules remain.

The migration runner records migration versions, so an earlier database that recorded
0033 with default PUBLIC execution is not repaired by corrected historical bytes.
A fresh-schema pass alone cannot close the reported upgrade defect. The original
failed database and failures must remain unchanged; no further historic SQL edit
is justified. Version 0035 revokes only PUBLIC EXECUTE on the exact two privileged
wrappers and their two renamed predecessors, then records version 35. No legitimate
lifecycle execution, owner, fixed search path, role membership, data or retention
duration changes.

Reviewed staged files before insertion into the root migration set (broad regression
was still using that set):

- `0035_lifecycle_execution_acl_upgrade.sql`, SHA-256
  `c0847a81756e8247195d04d182be33b426692ab29b1881ed933f119aadeda408`.
- `test_lifecycle_acl_upgrade.py`, SHA-256
  `8814f0ce0b94b029a9c9911245d556371aa75b468829b88bb459b257d8fb1e3f`.

The test creates a separate owned retained database, migrates through 0034,
reproduces PUBLIC access, proves 0033 already recorded, calls normal migrate_all
twice, checks four exact ACL/owner/definer/search-path results and one version-35
marker, then verifies ordinary denied calls and legitimate empty lifecycle purges.
Its deliberately vulnerable intermediate state remains isolated from other suites
and the original failed database. This is meaningful upgrade/control evidence;
actual test result must be recorded separately. Optional added membership assertion
or more specific permission-error assertion does not change the approved boundary.

Independent fresh baseline catalog inspection, reported in the recovery result
audit, already confirms the four expected ACLs and no app lifecycle membership.
That inspection does not substitute for the upgrade test or broad lifecycle behavior.
Functional semantic Gate C/D remains stopped independently of this unpaid repair.

## Reviewed test amendment

The staged test now also asserts `pii_app` is not a member of
`pii_evidence_lifecycle`. Reviewer inspected this addition; no further change to
the approved migration/boundary. Amended test SHA-256:
`7eea32a628316d53653e4ecef5e5eff121760645616a98299f0bc76c172e29b8`.
The prior test hash remains the reviewed precursor, not final executed evidence.
Final root-source execution is pending; approval of the assertion does not claim
that it already ran.
