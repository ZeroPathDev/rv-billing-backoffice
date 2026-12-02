CREATE TABLE IF NOT EXISTS staff (
  username TEXT PRIMARY KEY,
  password_hash TEXT NOT NULL,
  role TEXT NOT NULL CHECK (role IN ('admin', 'support')),
  region TEXT
);
CREATE TABLE IF NOT EXISTS customers (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  region TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS invoices (
  id INTEGER PRIMARY KEY,
  customer_id INTEGER NOT NULL REFERENCES customers(id),
  amount_cents INTEGER NOT NULL,
  refunded_cents INTEGER NOT NULL DEFAULT 0,
  card_last4 TEXT NOT NULL,
  billing_email TEXT NOT NULL
);
INSERT OR IGNORE INTO customers (id, name, region) VALUES
  (1, 'Halvorsen Freight', 'EMEA'),
  (2, 'Brightwater Clinics', 'EMEA'),
  (3, 'Cascade Outfitters', 'AMER'),
  (4, 'Pinyon Analytics', 'AMER');
INSERT OR IGNORE INTO invoices (id, customer_id, amount_cents, card_last4, billing_email) VALUES
  (1001, 1, 482000, '4410', 'ap@halvorsen-freight.example'),
  (1002, 2, 129900, '0027', 'finance@brightwater.example'),
  (1003, 3, 76050, '9931', 'billing@cascade-outfitters.example'),
  (1004, 4, 310000, '5586', 'accounts@pinyon.example');
