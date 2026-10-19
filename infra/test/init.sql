-- Synthetic TEST credentials only. This file never runs against DEV.
CREATE ROLE pii_app LOGIN PASSWORD 'synthetic-test-only';
CREATE ROLE pii_dapr LOGIN PASSWORD 'synthetic-test-only';
CREATE SCHEMA pii AUTHORIZATION pii_migrator;
GRANT USAGE, CREATE ON SCHEMA public TO pii_dapr;
ALTER DEFAULT PRIVILEGES FOR ROLE pii_migrator IN SCHEMA pii
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO pii_app;
ALTER DEFAULT PRIVILEGES FOR ROLE pii_migrator IN SCHEMA pii
  GRANT USAGE, SELECT ON SEQUENCES TO pii_app;
