PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS categories (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL COLLATE NOCASE, kind TEXT NOT NULL CHECK(kind IN ('income','expense')),
 active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0,1)), UNIQUE(name,kind)
);
CREATE TABLE IF NOT EXISTS imports (
 id INTEGER PRIMARY KEY, digest TEXT UNIQUE NOT NULL, source TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS transactions (
 id INTEGER PRIMARY KEY AUTOINCREMENT, transaction_date TEXT NOT NULL, category_id INTEGER NOT NULL REFERENCES categories(id) ON DELETE RESTRICT,
 amount INTEGER NOT NULL CHECK(typeof(amount)='integer' AND amount BETWEEN 1 AND 1000000000000),
 payment_method TEXT NOT NULL, note TEXT NOT NULL DEFAULT '', origin TEXT NOT NULL CHECK(origin IN ('manual','file','demo')),
 import_id INTEGER REFERENCES imports(id), created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS budgets (
 id INTEGER PRIMARY KEY AUTOINCREMENT, category_id INTEGER NOT NULL REFERENCES categories(id) ON DELETE RESTRICT,
 month TEXT NOT NULL, limit_amount INTEGER NOT NULL CHECK(typeof(limit_amount)='integer' AND limit_amount BETWEEN 1 AND 1000000000000), UNIQUE(category_id,month)
);
CREATE INDEX IF NOT EXISTS ix_transactions_date ON transactions(transaction_date);
CREATE INDEX IF NOT EXISTS ix_transactions_category ON transactions(category_id);
