# Temporary AWS access for local PII DEV

Local PII uses the shared DEV platform at `https://api-dev.suyogjoshi.com`.
Platform IAM checks a trusted workload and ACTIVE platform USER eligibility.
PII continues to enforce resource ownership and conversation authorization locally.

## Provisioned identities

- Account: `533267271027`; region: `ap-south-1`.
- Identity Center: enabled in Mumbai, using the Identity Center directory and
  approved single-account Organization `o-svixhiuvqd`.
- IAM Identity Center user: `suyog-dev`, with MFA registered.
- Permission set: `PlatformDevPiiDeveloper`, one-hour sessions. It can assume
  only the PII workload role and inspect the relevant DEV stack, API, Lambda
  configuration and workload role. It has no administration or direct API invoke permission.
- Workload role: `arn:aws:iam::533267271027:role/PiiDevWorkloadRole`.
- Trust: the exact Identity Center role in [trust policy](../../infra/aws/dev/pii-workload-trust.json).
  Removing every account assignment can cause AWS to recreate that SSO role with
  a different suffix. Review and update this exact trust if that happens.
- Workload permission: only `execute-api:Invoke` on
  `arn:aws:execute-api:ap-south-1:533267271027:xcq9lacaj4/$default/POST/internal/authorization/pii-v0.1`.
  See [permissions](../../infra/aws/dev/pii-workload-permissions.json).
- DEV stack: `suyogjoshi-platform-dev`. The deployed PII parameters are
  `PiiWorkloadRoleArn=arn:aws:iam::533267271027:role/PiiDevWorkloadRole` and
  `PiiAuthorizationApiId=xcq9lacaj4`. API stage is `$default`, not `dev`.

## Host AWS CLI v2

Add these sections to `%USERPROFILE%\.aws\config`. This file contains configuration,
not access keys. Preserve unrelated profiles.

```ini
[sso-session platform-dev]
sso_start_url = https://d-9f67585cd7.awsapps.com/start
sso_region = ap-south-1
sso_registration_scopes = sso:account:access

[profile platform-dev-sso]
sso_session = platform-dev
sso_account_id = 533267271027
sso_role_name = PlatformDevPiiDeveloper
region = ap-south-1
output = json

[profile pii-dev-workload]
role_arn = arn:aws:iam::533267271027:role/PiiDevWorkloadRole
source_profile = platform-dev-sso
role_session_name = pii-local-dev
region = ap-south-1
output = json
```

```powershell
aws sso login --profile platform-dev-sso
aws sts get-caller-identity --profile platform-dev-sso
aws sts get-caller-identity --profile pii-dev-workload
```

Expect the first ARN to contain `assumed-role/AWSReservedSSO_PlatformDevPiiDeveloper_`
and the second `assumed-role/PiiDevWorkloadRole/`. Neither should be root.
The browser's `botocore-client-platform-dev` consent is the CLI's SSO client.

## Windows Docker Desktop

Use temporary workload credentials in the container's runtime environment.
Do not mount the whole host AWS directory: it may contain unrelated permanent
credentials. Do not copy AWS caches or credentials into an image or `.env`.

From the repository, use the helper with your locally built Runtime image:

```powershell
aws sso login --profile platform-dev-sso
./scripts/run-dev-docker.ps1 -Image '<your-local-runtime-image>'
```

The helper verifies the workload identity, captures temporary credentials in memory,
passes environment variable names to Docker (no secret command-line values), and
restores the previous PowerShell environment afterward. Adapt container ports,
network and non-AWS Runtime settings for your existing local Dapr/PostgreSQL setup.
An image and a complete Runtime/Dapr deployment are separate prerequisites.

Docker administrators can inspect container environment credentials. Restrict local
Docker access. Static environment credentials expire within one hour and cannot
refresh inside the container. Rerun SSO login when needed, then recreate the
container with the helper to obtain fresh workload credentials.

## Signed smoke check

Install existing adapter dependencies: `python -m pip install -e '.[runtime,iam]'`.
Use the normal authenticated DEV login and GET `/me` to obtain your platform
user's `userId`; do not infer it from the AWS identity or query the database.

```powershell
python scripts/smoke_dev_iam.py --subject-id '<userId from authenticated DEV /me>'
```

The script signs only the DEV route with `execute-api`, sends the exact v0.1
contract for `pii.runtime.start`, and checks malformed, unsupported-action and
non-workload developer credentials are denied. It prints only status and pass/fail,
never credential values or signed headers. A network failure is not a denial.

## Secrets and boundaries

Never commit access keys, secret keys, session tokens, SSO caches, bearer tokens,
activation links, MFA codes, `.aws`, local environment files or credential exports.
Never create root access keys or use root credentials in CLI/Docker. The one-time
console bootstrap must not become routine developer access. This setup grants
no Lambda invoke, S3, DynamoDB, EC2, IAM mutation or Secrets Manager privileges to
the workload. PROD and website authentication settings are outside this setup.

## Verification record

2026-10-07: Identity Center developer activation/MFA completed; both CLI profiles
verified against account `533267271027`; workload trust, exact-route policy and
one-hour duration verified from IAM. Change set `pii-dev-workload-access-20261007`
changed only the two PII environment values on IdentityFunction, with no replacement.
Stack reached UPDATE_COMPLETE; Lambda configuration reports Successful and both
expected values. The platform user ID was obtained from the normal authenticated
DEV `/me` response (ACTIVE, USER); the personal identifier is not stored here.
All four live SigV4 smoke checks passed:

| Check | HTTP status | Result |
| --- | --- | --- |
| Workload role + ACTIVE USER, exact `pii.runtime.start` contract | 200 | Allowed |
| Workload role + malformed request | 400 | Denied |
| Workload role + unsupported action | 400 | Denied |
| Non-workload developer credentials | 403 | Denied |

Temporary credential injection into
an existing official Python container passed; adapter tests: five passed.
Full Runtime/Dapr container startup was not performed. The documentation/helpers
are proposed in a draft PR; fresh independent review is required before merging.
