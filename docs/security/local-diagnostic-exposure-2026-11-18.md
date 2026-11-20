# Local diagnostic credential exposure — 18 November 2026

A read-only deployment diagnostic printed a managed Academic Demo launcher's
database password in tool output. The diagnostic should have selected safe fields
instead of serializing the complete launcher state. This note deliberately contains
no secret, credential fingerprint, private record or copied output.

The observed exposure is retained conversation/tool output outside the credential's
intended protected configuration. The workflow did not copy the value into a file
or pull request, rotate it, or change database access. Public disclosure or misuse
has not been established; wider output retention/access needs the owner's review.

Coordinated credential rotation is recommended because of that exposure. Perform
it only under separate owner/operator authorization using a procedure that keeps
the database role credential, matching launcher configuration and required container
configuration consistent. Do not independently edit a password, recreate an
installation, reset ledgers or delete volumes. The
[managed-demo preservation rules](../development/teammate-demo-setup.md) still apply;
this corrective PR does not add or execute a rotation mechanism.

Subsequent diagnostics select explicit safe metadata and emit only field paths,
types, fingerprints and non-sensitive aggregate timings/counts. They do not dump
launcher state, environment variables, model payloads, credential values or
rejected content. Existing credentials and the running demo remain untouched.
