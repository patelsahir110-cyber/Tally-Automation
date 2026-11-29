-- ==============================================================================
-- Tally Automation: Supabase Schema Migration (Ozil Build Guide)
-- ==============================================================================

-- 1. Accounts: The guest account
CREATE TABLE IF NOT EXISTS accounts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    username TEXT UNIQUE NOT NULL,
    created_at TIMESTAMPTZ DEFAULT now()
);

-- Insert default guest-01 account
INSERT INTO accounts (username) 
VALUES ('guest-01')
ON CONFLICT (username) DO NOTHING;

-- 2. Companies: Tally company name, business type, owner type
CREATE TABLE IF NOT EXISTS companies (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    account_id UUID REFERENCES accounts(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    business_type TEXT DEFAULT 'trading',
    owner_type TEXT DEFAULT 'proprietor',
    created_at TIMESTAMPTZ DEFAULT now(),
    UNIQUE(account_id, name)
);

-- 3. Ledgers: Synced ledger name, group, last sync time
CREATE TABLE IF NOT EXISTS ledgers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    account_id UUID REFERENCES accounts(id) ON DELETE CASCADE,
    company_id UUID REFERENCES companies(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    group_name TEXT NOT NULL,
    last_sync_at TIMESTAMPTZ DEFAULT now(),
    UNIQUE(company_id, name)
);

-- 4. Statements: File name, bank ledger, row count, balances, progress
CREATE TABLE IF NOT EXISTS statements (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    account_id UUID REFERENCES accounts(id) ON DELETE CASCADE,
    company_id UUID REFERENCES companies(id) ON DELETE CASCADE,
    file_name TEXT NOT NULL,
    bank_ledger TEXT,
    row_count INT DEFAULT 0,
    opening_balance NUMERIC DEFAULT 0,
    closing_balance NUMERIC DEFAULT 0,
    progress INT DEFAULT 0,
    uploaded_at TIMESTAMPTZ DEFAULT now(),
    UNIQUE(company_id, file_name)
);

-- 5. Transactions: Date, raw narration, deposit, withdrawal, balance, assigned ledger, status
CREATE TABLE IF NOT EXISTS transactions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    statement_id UUID REFERENCES statements(id) ON DELETE CASCADE,
    account_id UUID REFERENCES accounts(id) ON DELETE CASCADE,
    row_no INT NOT NULL,
    date TEXT NOT NULL,
    raw_narration TEXT NOT NULL,
    deposit NUMERIC DEFAULT 0,
    withdrawal NUMERIC DEFAULT 0,
    balance NUMERIC DEFAULT 0,
    assigned_ledger TEXT DEFAULT '',
    status TEXT DEFAULT 'unassigned',
    created_at TIMESTAMPTZ DEFAULT now(),
    UNIQUE(statement_id, row_no)
);

-- 6. AI Suggestions: Party, type, ledger, group, confidence, reason, model name, rules version
CREATE TABLE IF NOT EXISTS ai_suggestions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    transaction_id UUID REFERENCES transactions(id) ON DELETE CASCADE,
    party TEXT DEFAULT '',
    type TEXT DEFAULT '',
    ledger TEXT DEFAULT '',
    group_name TEXT DEFAULT '',
    confidence TEXT DEFAULT 'Low',
    reason TEXT DEFAULT '',
    model_name TEXT DEFAULT 'llama-3.3-70b-versatile',
    rules_version TEXT DEFAULT 'v1.0',
    created_at TIMESTAMPTZ DEFAULT now()
);

-- 7. Party Memory: UPI ID or merchant text, approved party and ledger, times used
CREATE TABLE IF NOT EXISTS party_memory (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    account_id UUID REFERENCES accounts(id) ON DELETE CASCADE,
    company_id UUID REFERENCES companies(id) ON DELETE CASCADE,
    identifier TEXT NOT NULL,
    approved_party TEXT NOT NULL,
    approved_ledger TEXT NOT NULL,
    approved_group TEXT NOT NULL,
    times_used INT DEFAULT 1,
    last_used_at TIMESTAMPTZ DEFAULT now(),
    UNIQUE(company_id, identifier)
);

-- 8. Corrections: Old answer, corrected answer, narration, time
CREATE TABLE IF NOT EXISTS corrections (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    account_id UUID REFERENCES accounts(id) ON DELETE CASCADE,
    company_id UUID REFERENCES companies(id) ON DELETE CASCADE,
    old_answer TEXT,
    corrected_answer TEXT NOT NULL,
    narration TEXT NOT NULL,
    corrected_at TIMESTAMPTZ DEFAULT now()
);

-- 9. Posting Log: Voucher sent, Tally's reply, success or failure, time
CREATE TABLE IF NOT EXISTS posting_log (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    account_id UUID REFERENCES accounts(id) ON DELETE CASCADE,
    company_id UUID REFERENCES companies(id) ON DELETE CASCADE,
    voucher_id TEXT,
    tally_response TEXT,
    status TEXT,
    created_at TIMESTAMPTZ DEFAULT now()
);

-- 10. Activity Log: Action, affected record, old and new value, result, time
CREATE TABLE IF NOT EXISTS activity_log (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    account_id UUID REFERENCES accounts(id) ON DELETE CASCADE,
    company_id UUID REFERENCES companies(id) ON DELETE CASCADE,
    action TEXT NOT NULL,
    affected_record TEXT,
    old_value TEXT,
    new_value TEXT,
    result TEXT,
    created_at TIMESTAMPTZ DEFAULT now()
);

-- Row Level Security: enabled on every table with no public access policy
ALTER TABLE accounts ENABLE ROW LEVEL SECURITY;
ALTER TABLE companies ENABLE ROW LEVEL SECURITY;
ALTER TABLE ledgers ENABLE ROW LEVEL SECURITY;
ALTER TABLE statements ENABLE ROW LEVEL SECURITY;
ALTER TABLE transactions ENABLE ROW LEVEL SECURITY;
ALTER TABLE ai_suggestions ENABLE ROW LEVEL SECURITY;
ALTER TABLE party_memory ENABLE ROW LEVEL SECURITY;
ALTER TABLE corrections ENABLE ROW LEVEL SECURITY;
ALTER TABLE posting_log ENABLE ROW LEVEL SECURITY;
ALTER TABLE activity_log ENABLE ROW LEVEL SECURITY;
