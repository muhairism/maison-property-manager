"""Rebuild the small, explicitly fictional UAE v2 demonstration dataset."""

import json
from pathlib import Path

data = {
    name: []
    for name in [
        "properties",
        "units",
        "tenants",
        "leases",
        "invoices",
        "payments",
        "tickets",
        "events",
    ]
}
names = [
    "Camille Laurent",
    "Julien Moreau",
    "Chloé Bernard",
    "Antoine Dubois",
    "Léa Martin",
    "Hugo Lefèvre",
    "Manon Petit",
    "Louis Garnier",
]
rents = [
    650000,
    900000,
    600000,
    1250000,
    700000,
    950000,
    680000,
    1300000,
    350000,
    500000,
    380000,
    650000,
]
for i, (name, city, address) in enumerate(
    [
        ("Maison JVC", "Dubai", "Jumeirah Village Circle"),
        ("Maison Reem", "Abu Dhabi", "Al Reem Island"),
        ("Maison Majaz", "Sharjah", "Al Majaz"),
    ],
    1,
):
    data["properties"].append(dict(id=i, name=name, city=city, address=address))
for i, rent in enumerate(rents, 1):
    data["units"].append(
        dict(
            id=i,
            property_id=(i - 1) // 4 + 1,
            label=f"{(i - 1) % 4 + 1:02d}",
            bedrooms=[1, 2, 1, 3][(i - 1) % 4],
            rent_minor=rent,
        )
    )
unit_ids = [1, 2, 3, 5, 6, 9, 10, 11]
for i, name in enumerate(names, 1):
    uid = unit_ids[i - 1]
    data["tenants"].append(dict(id=i, name=name, email=f"tenant{i}@example.test"))
    data["leases"].append(
        dict(
            id=i,
            unit_id=uid,
            tenant_id=i,
            start_date="2026-01-01",
            end_date="2026-12-31" if i in [3, 7] else "2027-06-30",
            rent_minor=rents[uid - 1],
            status="active",
        )
    )
    data["invoices"].append(
        dict(
            id=i,
            lease_id=i,
            period="2026-12",
            due_date="2026-12-01",
            amount_minor=rents[uid - 1],
        )
    )
for i, amount in [
    (1, 650000),
    (2, 900000),
    (3, 540000),
    (4, 700000),
    (5, 950000),
    (6, 350000),
]:
    data["payments"].append(
        dict(
            id=i,
            invoice_id=i,
            amount_minor=amount,
            paid_date="2026-12-02",
            reference=f"DEMO-DEC-{i:03d}",
        )
    )
for i, (tenant, title, detail, category, priority, status) in enumerate(
    [
        (
            3,
            "Kitchen tap is leaking",
            "Water drips below the kitchen tap. Please arrange a repair.",
            "plumbing",
            "high",
            "open",
        ),
        (
            5,
            "Air conditioning not cooling the living room",
            "The AC is running but the living room is not cooling. Please inspect the unit.",
            "air_conditioning",
            "urgent",
            "in_progress",
        ),
        (
            1,
            "Hallway light needs replacement",
            "The light at the entrance no longer switches on.",
            "electrical",
            "normal",
            "open",
        ),
        (
            7,
            "Bedroom window handle is loose",
            "The handle has been tightened and tested.",
            "general",
            "normal",
            "resolved",
        ),
        (
            7,
            "Rent transfer awaiting confirmation",
            "The resident reported a bank transfer. Confirm its reference before recording a payment; the balance is unchanged.",
            "payment",
            "normal",
            "open",
        ),
    ],
    1,
):
    data["tickets"].append(
        dict(
            id=i,
            unit_id=unit_ids[tenant - 1],
            tenant_id=tenant,
            title=title,
            description=detail,
            category=category,
            priority=priority,
            status=status,
            created_date="2026-12-03",
            updated_date="2026-12-05",
            resolution="Handle tightened and tested with the tenant."
            if status == "resolved"
            else "",
        )
    )
    data["events"].append(
        dict(
            id=i,
            entity="ticket",
            entity_id=i,
            action=status,
            detail=title,
            occurred_at="2026-12-05T09:00:00+00:00",
        )
    )
data["events"].append(
    dict(
        id=6,
        entity="payment",
        entity_id=6,
        action="recorded",
        detail="December rent payment recorded for Hugo Lefèvre",
        occurred_at="2026-12-05T10:00:00+00:00",
    )
)
Path("data/sample.json").write_text(
    json.dumps(data, ensure_ascii=False, indent=2) + "\n"
)
