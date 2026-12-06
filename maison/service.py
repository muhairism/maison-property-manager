"""Application use cases. Every mutation commits its audit event atomically."""

from datetime import datetime, timezone
import sqlite3
from .db import get_db, transaction
from .domain import DomainError, text, identifier, money, iso_date, email, transition


def rows(sql, args=()):
    return [dict(r) for r in get_db().execute(sql, args)]


def one(conn, table, key):
    # table is selected by our use cases; values remain parameterized.
    record = conn.execute(
        f"SELECT * FROM {table} WHERE id=?", (identifier(key),)
    ).fetchone()
    if record is None:
        raise DomainError(f"{table.rstrip('s').capitalize()} not found.", 404)
    return record


def event(conn, entity, key, action, detail):
    conn.execute(
        "INSERT INTO events(entity,entity_id,action,detail,occurred_at) VALUES(?,?,?,?,?)",
        (
            entity,
            key,
            action,
            detail,
            datetime.now(timezone.utc).isoformat(timespec="seconds"),
        ),
    )


def create_tenant(data):
    name = text(data.get("name"), "Tenant name", 100)
    address = email(data.get("email"))
    with transaction() as conn:
        try:
            key = conn.execute(
                "INSERT INTO tenants(name,email) VALUES(?,?)", (name, address)
            ).lastrowid
        except sqlite3.IntegrityError:
            raise DomainError("A tenant with this email already exists.", 409) from None
        event(conn, "tenant", key, "created", f"Tenant {name} added")
    return key


def create_property(data):
    values = [
        text(data.get(k), k.capitalize(), 150) for k in ("name", "address", "city")
    ]
    with transaction() as conn:
        key = conn.execute(
            "INSERT INTO properties(name,address,city) VALUES(?,?,?)", values
        ).lastrowid
        event(conn, "property", key, "created", f"Property {values[0]} added")
    return key


def create_unit(data):
    pid = identifier(data.get("property_id"), "Property ID")
    label = text(data.get("label"), "Unit label", 40)
    beds = data.get("bedrooms")
    if isinstance(beds, bool) or not isinstance(beds, int) or not 0 <= beds <= 20:
        raise DomainError("Bedrooms must be between 0 and 20.")
    rent = money(data.get("rent"))
    with transaction() as conn:
        one(conn, "properties", pid)
        try:
            key = conn.execute(
                "INSERT INTO units(property_id,label,bedrooms,rent_minor) VALUES(?,?,?,?)",
                (pid, label, beds, rent),
            ).lastrowid
        except sqlite3.IntegrityError:
            raise DomainError(
                "This property already has a unit with that label.", 409
            ) from None
        event(conn, "unit", key, "created", f"Unit {label} added")
    return key


def create_lease(data):
    uid = identifier(data.get("unit_id"), "Unit ID")
    tid = identifier(data.get("tenant_id"), "Tenant ID")
    start = iso_date(data.get("start_date"), "Start date")
    end = iso_date(data.get("end_date"), "End date")
    rent = money(data.get("rent"))
    if end < start:
        raise DomainError("End date must be on or after start date.")
    with transaction() as conn:
        one(conn, "units", uid)
        tenant = one(conn, "tenants", tid)
        overlap = conn.execute(
            "SELECT id FROM leases WHERE unit_id=? AND start_date<=? AND end_date>=?",
            (uid, end, start),
        ).fetchone()
        if overlap:
            raise DomainError(
                "This unit already has a lease covering part of this period.", 409
            )
        key = conn.execute(
            "INSERT INTO leases(unit_id,tenant_id,start_date,end_date,rent_minor) VALUES(?,?,?,?,?)",
            (uid, tid, start, end, rent),
        ).lastrowid
        event(conn, "lease", key, "created", f"Lease created for {tenant['name']}")
    return key


def end_lease(key, data, as_of):
    end = iso_date(data.get("end_date"), "End date")
    if end > as_of:
        raise DomainError("Actual end date cannot be after the reporting date.")
    with transaction() as conn:
        lease = one(conn, "leases", key)
        if lease["status"] == "ended":
            raise DomainError("This lease has already ended.", 409)
        if not lease["start_date"] <= end <= lease["end_date"]:
            raise DomainError("End date must fall within the lease term.")
        conn.execute(
            "UPDATE leases SET end_date=?,status='ended' WHERE id=?", (end, key)
        )
        event(
            conn,
            "lease",
            key,
            "ended",
            f"Lease ended on {end}; financial history retained",
        )
    return key


def create_invoice(data):
    lid = identifier(data.get("lease_id"), "Lease ID")
    due = iso_date(data.get("due_date"), "Due date")
    period = text(data.get("period"), "Period", 7)
    if len(period) != 7 or due[:7] != period:
        raise DomainError("Period must be YYYY-MM and match the due month.")
    with transaction() as conn:
        lease = one(conn, "leases", lid)
        if not lease["start_date"] <= due <= lease["end_date"]:
            raise DomainError("The due date must fall within the lease term.")
        try:
            key = conn.execute(
                "INSERT INTO invoices(lease_id,period,due_date,amount_minor) VALUES(?,?,?,?)",
                (lid, period, due, lease["rent_minor"]),
            ).lastrowid
        except sqlite3.IntegrityError:
            raise DomainError(
                "A rent charge already exists for this lease and month.", 409
            ) from None
        event(conn, "invoice", key, "created", f"Rent charge created for {period}")
    return key


def record_payment(data, as_of):
    iid = identifier(data.get("invoice_id"), "Invoice ID")
    amount = money(data.get("amount"))
    paid = iso_date(data.get("paid_date"), "Payment date")
    reference = text(data.get("reference"), "Payment reference", 100)
    if paid > as_of:
        raise DomainError("Payment date cannot be after the reporting date.")
    with transaction() as conn:
        previous = conn.execute(
            "SELECT * FROM payments WHERE reference=?", (reference,)
        ).fetchone()
        if previous:
            if (
                previous["invoice_id"],
                previous["amount_minor"],
                previous["paid_date"],
            ) == (iid, amount, paid):
                return previous["id"], False
            raise DomainError(
                "That payment reference belongs to a different payment.", 409
            )
        invoice = one(conn, "invoices", iid)
        total = conn.execute(
            "SELECT COALESCE(SUM(amount_minor),0) FROM payments WHERE invoice_id=?",
            (iid,),
        ).fetchone()[0]
        if amount > invoice["amount_minor"] - total:
            raise DomainError("Payment exceeds the outstanding balance.", 409)
        key = conn.execute(
            "INSERT INTO payments(invoice_id,amount_minor,paid_date,reference) VALUES(?,?,?,?)",
            (iid, amount, paid, reference),
        ).lastrowid
        event(
            conn,
            "payment",
            key,
            "recorded",
            f"Payment {reference}: AED {amount / 100:.2f}",
        )
    return key, True


def create_ticket(data, as_of):
    uid = identifier(data.get("unit_id"), "Unit ID")
    tid = (
        identifier(data["tenant_id"], "Tenant ID")
        if data.get("tenant_id") is not None
        else None
    )
    title = text(data.get("title"), "Title", 140)
    detail = text(data.get("description"), "Description", 2000)
    category = data.get("category")
    priority = data.get("priority")
    if not isinstance(category, str) or category not in {
        "plumbing",
        "electrical",
        "air_conditioning",
        "heating",
        "general",
        "payment",
    }:
        raise DomainError("Choose a valid request type.")
    if not isinstance(priority, str) or priority not in {"normal", "high", "urgent"}:
        raise DomainError("Choose a valid priority.")
    if category == "payment" and tid is None:
        raise DomainError("A payment issue requires the unit's current tenant.")
    with transaction() as conn:
        one(conn, "units", uid)
        if tid is not None:
            one(conn, "tenants", tid)
            linked = conn.execute(
                "SELECT id FROM leases WHERE unit_id=? AND tenant_id=? AND start_date<=? AND end_date>=?",
                (uid, tid, as_of, as_of),
            ).fetchone()
            if not linked:
                raise DomainError(
                    "The tenant must have a lease for this unit on the reporting date.",
                    409,
                )
        key = conn.execute(
            "INSERT INTO tickets(unit_id,tenant_id,title,description,category,priority,status,created_date,updated_date) VALUES(?,?,?,?,?,?,'open',?,?)",
            (uid, tid, title, detail, category, priority, as_of, as_of),
        ).lastrowid
        event(conn, "ticket", key, "opened", title)
    return key


def update_ticket(key, data, as_of):
    new = data.get("status")
    with transaction() as conn:
        ticket = one(conn, "tickets", key)
        resolution = transition(ticket["status"], new, data.get("resolution"))
        conn.execute(
            "UPDATE tickets SET status=?,resolution=?,updated_date=? WHERE id=?",
            (new, resolution, as_of, key),
        )
        event(
            conn,
            "ticket",
            key,
            new,
            resolution or f"Request moved to {new.replace('_', ' ')}",
        )
    return key


def snapshot(as_of):
    """Return a consistent read snapshot with all ledger metrics derived from payments."""
    conn = get_db()
    conn.execute("BEGIN")
    try:
        properties = rows("SELECT * FROM properties ORDER BY id")
        units = rows(
            "SELECT u.*,p.name property_name,p.city FROM units u JOIN properties p ON p.id=u.property_id ORDER BY u.id"
        )
        tenants = rows("SELECT * FROM tenants ORDER BY name")
        leases = rows(
            "SELECT l.*,t.name tenant_name,u.label unit_label,p.name property_name FROM leases l JOIN tenants t ON t.id=l.tenant_id JOIN units u ON u.id=l.unit_id JOIN properties p ON p.id=u.property_id ORDER BY l.id"
        )
        invoices = rows(
            """SELECT i.*,l.unit_id,t.name tenant_name,u.label unit_label,p.name property_name,
           COALESCE((SELECT SUM(x.amount_minor) FROM payments x WHERE x.invoice_id=i.id AND x.paid_date<=?),0) paid_minor
           FROM invoices i JOIN leases l ON l.id=i.lease_id JOIN tenants t ON t.id=l.tenant_id
           JOIN units u ON u.id=l.unit_id JOIN properties p ON p.id=u.property_id ORDER BY i.due_date,i.id""",
            (as_of,),
        )
        for i in invoices:
            i["balance_minor"] = i["amount_minor"] - i["paid_minor"]
            i["state"] = (
                "paid"
                if i["balance_minor"] == 0
                else ("overdue" if i["due_date"] < as_of else "pending")
            )
        tickets = rows(
            'SELECT r.*,COALESCE(t.name, \'Unit service\') tenant_name,u.label unit_label,p.name property_name FROM tickets r LEFT JOIN tenants t ON t.id=r.tenant_id JOIN units u ON u.id=r.unit_id JOIN properties p ON p.id=u.property_id ORDER BY CASE r.priority WHEN "urgent" THEN 0 WHEN "high" THEN 1 ELSE 2 END,r.id DESC'
        )
        payments = rows("SELECT * FROM payments ORDER BY paid_date DESC,id DESC")
        events = rows("SELECT * FROM events ORDER BY id DESC LIMIT 50")
        occupied = {
            l["unit_id"] for l in leases if l["start_date"] <= as_of <= l["end_date"]
        }
        month = as_of[:7]
        monthly = [i for i in invoices if i["period"] == month]
        due = sum(i["amount_minor"] for i in monthly)
        collected = sum(i["paid_minor"] for i in monthly)
        metrics = {
            "units": len(units),
            "occupied": len(occupied),
            "occupancy_pct": round(100 * len(occupied) / len(units), 1) if units else 0,
            "rent_due_minor": due,
            "collected_minor": collected,
            "collection_pct": round(100 * collected / due, 1) if due else 0,
            "overdue_minor": sum(
                i["balance_minor"] for i in invoices if i["state"] == "overdue"
            ),
            "open_tickets": sum(t["status"] != "resolved" for t in tickets),
        }
        return dict(
            as_of=as_of,
            currency="AED",
            properties=properties,
            units=units,
            tenants=tenants,
            leases=leases,
            invoices=invoices,
            payments=payments,
            tickets=tickets,
            events=events,
            metrics=metrics,
        )
    finally:
        conn.commit()
