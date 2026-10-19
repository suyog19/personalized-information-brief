# Cluster 6 dormant-foundation independent implementation review

19 October 2026. Reviewed source is `db5d3490128eb83c48ecb07d4f03e22de5e41672`.
These are separately executed Codex reviewer agents, not human CODEOWNER/security
approval. They did not author the implementation. Primary author fixed findings.
The review covers the dormant components only, not the requested full capability.

| Reviewer | Existing review lanes / method | Final disposition |
| --- | --- | --- |
| `/root/c6_assurance_review` | Research Intelligence; Evidence & Independent Evaluation. Independent source/contract inspection, unit suite execution (27 PASS at that point), separate two-dependent-outcome reproduction. | Two Major findings corrected and rereviewed. No remaining Critical/Major within reviewed assurance scope. |
| `/root/c6_policy_review` | Product & Platform; IAM/privacy/retention, SQL/lifecycle/concurrency. Read-only policy and source review, followed by targeted rereviews. Parent's PostgreSQL results were not independently rerun by this reviewer. | Policy authority established; five Major implementation concerns corrected and rereviewed. No remaining Critical/Major within dormant persistence scope. |
| `/root/c6_owner_boundary_review` | Relevance & Personalization; Ongoing Fulfilment & Meaningful Change. Independent source/contract/pilot-policy and test-source inspection; no execution. | No Critical/Major found in dormant scope. No C1/C5 semantic mutations or parent research/World/fulfilment effects introduced. |

## Findings and resolutions

| Finding | Severity | Resolution / deterministic evidence |
| --- | --- | --- |
| Review reconstructed a singleton proposal, rejecting valid dependent outcomes. | Major | Separate context-reference validation preserves the original graph. Per-outcome stable review operation hashes prevent collisions. Independent two-outcome reproduction plus unit regression PASS. |
| Exported dependencies omitted rights and original observation lineage. | Major | Export includes rights, origins, attribution, policy, authorization resource and explicit dependencies for every consulted entry. Unit regression PASS. Application must still persist/revalidate the full manifest. |
| Receipt hashes alone could stand in for actual owner receipts. | Integration requirement | Review input requires exact hashes of admitted OWNER_RECEIPT entries; selected content must match all manifest hashes. Unit positive/negative tests PASS. Trusted receipt admission is still unimplemented. |
| Replacing lifecycle entry point could lose existing named worker EXECUTE ACLs. | Major upgrade risk | Transfer existing named grants to wrapper, revoke obsolete direct entry, preserve PUBLIC denial. Verified on fresh version-35 database upgraded to 36 with a named synthetic worker. Both privilege checks and actual new-entry invocation PASS. Documented local provisioning also regrants its established entry point. |
| Separate wall-clock defaults could violate the 30-day bound by microseconds. | Major | One database timestamp sets creation and maximum deadline. PostgreSQL create/duplicate tests PASS. |
| Repository history/append could use an obsolete tracking fence. | Major | Check current canonical ref/version and edit token while holding retention and tracking locks. PostgreSQL drift tests PASS. Conservative denial after edits; automatic historical-thread refresh is not implemented. |
| Empty thread/replay barrier deletable under packaged broad DML grants. | Major | Unconditional thread DELETE guard. PostgreSQL test under actual `pii_app` role with broad DML grant PASS. |
| Late expression insert could race privileged purge. | Major | Expression INSERT trigger acquires retention, tracking and thread locks and rechecks eligibility. Two-connection advisory-lock/purge race test PASS. |

The last two executable checks and worker-ACL upgrade exercise were added after the
reviewer's final source reread. They were executed by the primary author and are
not represented as independently executed tests.

Reviewed source hashes, matching the final ownership review:

| File | SHA256 |
| --- | --- |
| `src/pib/core/conversation.py` | `bb922924eb189b2e7da0566d29d1141196c68ab88f9a2b4808edd66d57d07c11` |
| `src/pib/agents/conversation/semantic.py` | `de892196ab6d853d3d1a02d7dc617f0bd94c61df7d5071914c5917bf725805f9` |
| `src/pib/application/services/conversation_assurance.py` | `b58029219b3b63fe1611913b2ebb0451f45ed20ef79bc355c56a9deb1e5313a3` |
| `src/pib/persistence/conversations.py` | `39c578d0492fffb16c6f437c437df5d600ea403ba8dd899cb05230775e299b8d` |
| `src/pib/adapters/postgres/conversations.py` | `0efe9d531f6b60db970d32d7f401792c0c59f0a8b6d3230f1b6af64df4fa0f51` |
| `migrations/0036_conversation_foundation.sql` | `365229ce0d8fbaf146b5508ab99f3e2069f75215140008d00aec9fba3dfba995` |

## Explicit review limits

No product API/UI, authoritative context assembler, durable conversational Runtime,
successful answer publication, child research/evaluator/completion integration,
C5 handoff or inclusive funded composition exists in this revision. Consequently
these reviews cannot approve their security, behavior or acceptance readiness.
Repository adapters are internal trusted persistence, not standalone IAM/rights
boundaries. Future services must verify real IAM, exact ownership, live source
rights and restore authority before all admission/read/replay/release operations.

The pilot retention policy exists; actual provider/backup/restore guarantees remain
unverified. No universal erasure assertion. No paid calls, Holdout tuning, IAM
changes, hosted CI, push, PR or merge were performed by these reviews.
