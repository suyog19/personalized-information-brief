#!/bin/sh
set -eu
# Cloud-only bootstrap: the serving roles never share the migrator password.
test "$POSTGRES_PASSWORD" != "$PIB_APP_PASSWORD"
test "$POSTGRES_PASSWORD" != "$PIB_DAPR_PASSWORD"
test "$PIB_APP_PASSWORD" != "$PIB_DAPR_PASSWORD"
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
  --set=app_password="$PIB_APP_PASSWORD" --set=dapr_password="$PIB_DAPR_PASSWORD" <<'SQL'
CREATE ROLE pii_app LOGIN PASSWORD :'app_password';
CREATE ROLE pii_dapr LOGIN PASSWORD :'dapr_password';
CREATE SCHEMA IF NOT EXISTS pii AUTHORIZATION pii_migrator;
GRANT CONNECT ON DATABASE pii_dev TO pii_app, pii_dapr;
GRANT USAGE, CREATE ON SCHEMA public TO pii_dapr;
ALTER DEFAULT PRIVILEGES FOR ROLE pii_migrator IN SCHEMA pii
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO pii_app;
ALTER DEFAULT PRIVILEGES FOR ROLE pii_migrator IN SCHEMA pii
  GRANT USAGE, SELECT ON SEQUENCES TO pii_app;
SQL
