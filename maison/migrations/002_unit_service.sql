-- Preserve v1 requests while allowing service work on a unit with no tenant.
BEGIN IMMEDIATE;
CREATE TABLE tickets_v2 (
 id INTEGER PRIMARY KEY, unit_id INTEGER NOT NULL REFERENCES units(id), tenant_id INTEGER REFERENCES tenants(id),
 title TEXT NOT NULL, description TEXT NOT NULL, category TEXT NOT NULL,
 priority TEXT NOT NULL CHECK(priority IN ('normal','high','urgent')),
 status TEXT NOT NULL CHECK(status IN ('open','in_progress','resolved')),
 created_date TEXT NOT NULL, updated_date TEXT NOT NULL, resolution TEXT NOT NULL DEFAULT ''
);
INSERT INTO tickets_v2 SELECT * FROM tickets;
DROP TABLE tickets;
ALTER TABLE tickets_v2 RENAME TO tickets;
COMMIT;
