# UAE sample provenance — fictional-uae-v2

The user explicitly requested UAE properties/data, AED amounts, and fictional French tenant names. `data/sample.json` provides three **fictional buildings** in real UAE localities, twelve units, eight tenants/leases/charges, six payments and five service/payment requests. No personal records, scraped listings or commercial rent observations are used. Tenant addresses use the reserved `example.test` domain.

| Fictional building | Real locality | Geographic reference |
|---|---|---|
| Maison JVC | Jumeirah Village Circle, Dubai | [Nakheel](https://www.nakheel.com/en/developments/nakheel-projects/jumeirahvillagecircle) |
| Maison Reem | Al Reem Island, Abu Dhabi | [Visit Abu Dhabi](https://visitabudhabi.ae/en/where-to-go/islands/al-reem-island) |
| Maison Majaz | Al Majaz, Sharjah | [Visit Sharjah](https://www.visitsharjah.com/en/regions/sharjah-city/al-majaz-waterfront/) |

References support the locations only, not the invented buildings or rents. Checked 6 December 2026. Amounts are illustrative monthly AED values, not exchange-rate conversions or market estimates. AC faults and an unconfirmed bank transfer illustrate local property operations without claiming legal or banking integration.

Independent December oracle: charges 6,500 + 9,000 + 6,000 + 7,000 + 9,500 + 3,500 + 5,000 + 3,800 = **50,300 AED**. Payments 6,500 + 9,000 + 5,400 + 7,000 + 9,500 + 3,500 = **40,900 AED**. Remaining balances 600 + 5,000 + 3,800 = **9,400 AED**; collection **81.3%**, occupancy **8/12 (66.7%)**, unresolved requests **4**. A reported/unconfirmed payment does not reduce a balance.

Regenerate with `uv run --locked python scripts/make_sample.py`; compare the resulting JSON before replacing an existing database. Seeding never overwrites existing records. Migration 002 upgrades earlier ticket schema without discarding history; geographic sample replacement is a separate choice, not an automatic migration of user data.
