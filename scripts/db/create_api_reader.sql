-- A Postgres user for the API that can only READ the index (least privilege).
--
-- Why: the API and `make ingest` used to share one DATABASE_URL, so the service that
-- only answers questions also held DELETE/DROP on every table. A bug, a future tool,
-- or an injected SQL string in the API could wipe the index. Now only ingest
-- (the owner user) can write.
--
-- (In an SQL editor without psql, replace :'reader_password' with '<strong password>'.)
-- Run ONCE as the owner (the user `make ingest` uses), e.g. in the Neon SQL editor or:
--   psql "$OWNER_DATABASE_URL" -v reader_password='<strong password>' \
--        -f scripts/db/create_api_reader.sql
-- Then put this user in the API's DATABASE_URL (Cloud Run secret) and set
-- DB_READ_ONLY=true for the API.

CREATE ROLE rag_api_reader LOGIN PASSWORD :'reader_password';

-- Connect to this database and see its tables, nothing more.
DO $$ BEGIN
    EXECUTE format('GRANT CONNECT ON DATABASE %I TO rag_api_reader', current_database());
END $$;
GRANT USAGE ON SCHEMA public TO rag_api_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO rag_api_reader;

-- Tables the owner creates later (a re-created index) are readable too, still read-only.
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO rag_api_reader;
