-- Clara AI Pipeline — Supabase Schema
-- Run this in your Supabase project → SQL Editor

-- ── Accounts table ────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS clara_accounts (
  id            BIGSERIAL PRIMARY KEY,
  account_id    TEXT UNIQUE NOT NULL,
  company_name  TEXT,
  industry      TEXT,
  address       TEXT,
  primary_phone TEXT,
  backup_phone  TEXT,
  timeout_sec   INTEGER,
  callback_min  INTEGER,
  services      JSONB DEFAULT '[]',
  emergencies   JSONB DEFAULT '[]',
  constraints   JSONB DEFAULT '[]',
  crm_systems   JSONB DEFAULT '[]',
  geo_area      TEXT,
  nine11        BOOLEAN DEFAULT FALSE,
  verification  BOOLEAN DEFAULT FALSE,
  rotating      BOOLEAN DEFAULT FALSE,
  v2_changes    INTEGER DEFAULT 0,
  v2_resolved   INTEGER DEFAULT 0,
  v2_open       INTEGER DEFAULT 0,
  updated_at    TIMESTAMPTZ DEFAULT NOW()
);

-- ── Full memo + spec storage ──────────────────────────────────
CREATE TABLE IF NOT EXISTS clara_pipeline_outputs (
  id          BIGSERIAL PRIMARY KEY,
  account_id  TEXT NOT NULL REFERENCES clara_accounts(account_id) ON DELETE CASCADE,
  version     TEXT NOT NULL CHECK (version IN ('v1','v2')),
  memo        JSONB NOT NULL,
  agent_spec  JSONB NOT NULL,
  changelog   JSONB,
  updated_at  TIMESTAMPTZ DEFAULT NOW(),
  UNIQUE(account_id, version)
);

-- ── Task tracker ──────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS clara_tasks (
  id          BIGSERIAL PRIMARY KEY,
  account_id  TEXT NOT NULL,
  company_name TEXT,
  version     TEXT NOT NULL,
  status      TEXT NOT NULL,
  created_at  TIMESTAMPTZ DEFAULT NOW()
);

-- ── Row-level security (auth.uid() must match) ────────────────
ALTER TABLE clara_accounts        ENABLE ROW LEVEL SECURITY;
ALTER TABLE clara_pipeline_outputs ENABLE ROW LEVEL SECURITY;
ALTER TABLE clara_tasks           ENABLE ROW LEVEL SECURITY;

-- Allow authenticated users to read/write all rows (single-team setup)
CREATE POLICY "authenticated_rw" ON clara_accounts
  FOR ALL TO authenticated USING (true) WITH CHECK (true);

CREATE POLICY "authenticated_rw" ON clara_pipeline_outputs
  FOR ALL TO authenticated USING (true) WITH CHECK (true);

CREATE POLICY "authenticated_rw" ON clara_tasks
  FOR ALL TO authenticated USING (true) WITH CHECK (true);

-- ── Helpful indexes ───────────────────────────────────────────
CREATE INDEX IF NOT EXISTS idx_clara_accounts_id  ON clara_accounts(account_id);
CREATE INDEX IF NOT EXISTS idx_clara_outputs_acct ON clara_pipeline_outputs(account_id);
CREATE INDEX IF NOT EXISTS idx_clara_tasks_acct   ON clara_tasks(account_id);
