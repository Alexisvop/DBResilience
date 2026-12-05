\getenv lab_token DBR_LAB_TOKEN
\getenv lab_project DBR_PROJECT
BEGIN;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
CREATE SCHEMA lab AUTHORIZATION dbresilience_owner;
SET LOCAL ROLE dbresilience_owner;
SET LOCAL search_path = lab, pg_catalog;
CREATE TABLE lab_metadata (
    singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton),
    project text NOT NULL CHECK (project ~ '^dbresilience_[a-z0-9_]+$' AND length(project) <= 48),
    phase integer NOT NULL CHECK (phase = 1),
    token text NOT NULL,
    database_name text NOT NULL
);
INSERT INTO lab_metadata VALUES (true, :'lab_project', 1, :'lab_token', current_database());
CREATE TABLE accounts (
    account_id bigint PRIMARY KEY CHECK (account_id > 0),
    owner_label text NOT NULL CHECK (owner_label LIKE 'Synthetic owner %'),
    initial_balance_cents bigint NOT NULL CHECK (initial_balance_cents >= 0),
    balance_cents bigint NOT NULL CHECK (balance_cents >= 0),
    created_at timestamptz NOT NULL DEFAULT transaction_timestamp(),
    updated_at timestamptz NOT NULL DEFAULT transaction_timestamp()
);
CREATE TABLE transfers (
    transfer_id uuid PRIMARY KEY,
    from_account bigint NOT NULL REFERENCES accounts,
    to_account bigint NOT NULL REFERENCES accounts,
    amount_cents bigint NOT NULL CHECK (amount_cents > 0),
    state text NOT NULL DEFAULT 'confirmed' CHECK (state = 'confirmed'),
    confirmed_at timestamptz NOT NULL DEFAULT transaction_timestamp(),
    CHECK (from_account <> to_account)
);
CREATE TABLE ledger_entries (
    transfer_id uuid NOT NULL REFERENCES transfers,
    account_id bigint NOT NULL REFERENCES accounts,
    delta_cents bigint NOT NULL CHECK (delta_cents <> 0),
    PRIMARY KEY (transfer_id, account_id)
);
CREATE INDEX ledger_account_idx ON ledger_entries(account_id);
CREATE FUNCTION seed_accounts() RETURNS bigint
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, lab AS $$
DECLARE inserted bigint;
BEGIN
    INSERT INTO lab.accounts(account_id, owner_label, initial_balance_cents, balance_cents)
    SELECT n, 'Synthetic owner ' || n, 100000, 100000 FROM generate_series(1, 10) n
    ON CONFLICT (account_id) DO NOTHING;
    GET DIAGNOSTICS inserted = ROW_COUNT;
    RETURN inserted;
END $$;
REVOKE ALL ON FUNCTION seed_accounts() FROM PUBLIC;
GRANT USAGE ON SCHEMA lab TO dbresilience_app;
GRANT SELECT ON accounts, transfers, ledger_entries, lab_metadata TO dbresilience_app;
GRANT UPDATE (balance_cents, updated_at) ON accounts TO dbresilience_app;
GRANT INSERT ON transfers, ledger_entries TO dbresilience_app;
GRANT EXECUTE ON FUNCTION seed_accounts() TO dbresilience_app;
COMMIT;
