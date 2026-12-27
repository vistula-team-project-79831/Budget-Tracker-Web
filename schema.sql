CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    type TEXT NOT NULL,
    monthly_limit REAL
);

CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    amount REAL NOT NULL,
    date TEXT NOT NULL,
    description TEXT,
    category_id INTEGER NOT NULL,
    FOREIGN KEY (category_id) REFERENCES categories (id)
);

INSERT OR IGNORE INTO categories (id, name, type, monthly_limit) VALUES
    (1, 'Salary', 'income', NULL),
    (2, 'Food', 'expense', 800),
    (3, 'Transport', 'expense', 150),
    (4, 'Entertainment', 'expense', 200);
