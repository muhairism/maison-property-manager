PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS properties (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL, address TEXT NOT NULL, city TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS units (
 id INTEGER PRIMARY KEY, property_id INTEGER NOT NULL REFERENCES properties(id),
 label TEXT NOT NULL, bedrooms INTEGER NOT NULL CHECK(bedrooms BETWEEN 0 AND 20),
 rent_minor INTEGER NOT NULL CHECK(rent_minor>0), UNIQUE(property_id,label)
);
CREATE TABLE IF NOT EXISTS tenants (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL COLLATE NOCASE UNIQUE
);
CREATE TABLE IF NOT EXISTS leases (
 id INTEGER PRIMARY KEY, unit_id INTEGER NOT NULL REFERENCES units(id),
 tenant_id INTEGER NOT NULL REFERENCES tenants(id), start_date TEXT NOT NULL, end_date TEXT NOT NULL,
 rent_minor INTEGER NOT NULL CHECK(rent_minor>0), status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','ended')),
 CHECK(end_date>=start_date)
);
CREATE INDEX IF NOT EXISTS lease_unit_dates ON leases(unit_id,start_date,end_date);
CREATE TABLE IF NOT EXISTS invoices (
 id INTEGER PRIMARY KEY, lease_id INTEGER NOT NULL REFERENCES leases(id), period TEXT NOT NULL,
 due_date TEXT NOT NULL, amount_minor INTEGER NOT NULL CHECK(amount_minor>0), UNIQUE(lease_id,period)
);
CREATE TABLE IF NOT EXISTS payments (
 id INTEGER PRIMARY KEY, invoice_id INTEGER NOT NULL REFERENCES invoices(id),
 amount_minor INTEGER NOT NULL CHECK(amount_minor>0), paid_date TEXT NOT NULL,
 reference TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS tickets (
 id INTEGER PRIMARY KEY, unit_id INTEGER NOT NULL REFERENCES units(id), tenant_id INTEGER NOT NULL REFERENCES tenants(id),
 title TEXT NOT NULL, description TEXT NOT NULL, category TEXT NOT NULL,
 priority TEXT NOT NULL CHECK(priority IN ('normal','high','urgent')),
 status TEXT NOT NULL CHECK(status IN ('open','in_progress','resolved')),
 created_date TEXT NOT NULL, updated_date TEXT NOT NULL, resolution TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS events (
 id INTEGER PRIMARY KEY, entity TEXT NOT NULL, entity_id INTEGER NOT NULL,
 action TEXT NOT NULL, detail TEXT NOT NULL, occurred_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS payment_invoice_date ON payments(invoice_id,paid_date);
