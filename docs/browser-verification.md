# Browser verification record — 6 December 2026

Executed using the real Waitress server and SQLite database in the in-app browser. This was an agent-operated browser check, not an automated Playwright test suite or a human usability study. Automated API and CLI tests provide the repeatable regression suite. Browser test records were kept separate from the committed seed fixture.

| Check | Observed outcome |
|---|---|
| Create Élodie Rousseau with a reserved example.test address | Appeared in tenant directory |
| Create a lease for Maison Voltaire, unit 04 | Tenant linked to unit with the selected dates and rent |
| Create a monthly rent charge | Charge visible with due-date status and correct agreed rent |
| Search for the tenant | Ledger reduced to the matching charge |
| Attempt a payment 0.01 above the balance | Form remained open with a clear overpayment error |
| Correct to full payment and submit | Charge displayed Paid and zero balance |
| Open a radiator request for that tenant/unit | Request appeared Open with selected priority and category |
| Start work, resolve with an outcome and inspect details | In progress then Resolved; all three events visible |
| Read-only detail dialog | Found and fixed a CSS hidden-button issue; rechecked that only Close remained |
| Change currency to AED | Rebuilt fixture and database; verified dashboard, property rents and footer; The final 78-test suite passed against AED fields |
| Property filter | Selecting Maison Voltaire showed only its four units |
| 390 × 844 viewport | Responsive layout; document width 390 px, no page-level horizontal overflow; tables/navigation scroll locally |
| Mobile request form and Escape | Form opened and Escape closed it |
| Input labels / browser console | No unlabeled input in the inspected dashboard DOM; no captured error/warning logs in the inspected browser session |

Screenshots: `screenshots/overview.png` (AED seeded portfolio), `screenshots/mobile.png` (390 × 844). Full tenant/payment/maintenance interaction was exercised before the final currency-only refactor; AED API tests and display checks were rerun afterwards. This distinction prevents overstating the exact UI regression coverage.

Limits: one browser engine, two viewports, no screen-reader certification, no real tenant data, no multi-user or penetration test, no measured human task completion time. Keyboard/focus inspection was limited; a complete accessibility audit remains future work.

## UAE and local AI revision

The revised real Waitress preview ran separately on port 5056 with a disposable copy of `fictional-uae-v2`. Source and canonical seed were kept separate from browser-created tickets.

| Additional check | Observed outcome |
|---|---|
| UAE overview and property directory | Dubai/JVC, Abu Dhabi/Reem, Sharjah/Majaz; AED 50,300 charges, 40,900 collected, 9,400 overdue |
| Report issue from vacant Maison JVC unit 04 | Unit preselected; request saved with no tenant; Maintenance queue confirmation |
| Local AI: unconfirmed rent transfer, Maison Majaz unit 02 | Real n8n/Ollama returned a Payment issue draft for Accounts; initial 1.5B misrouting was corrected with a revised prompt and 3B model |
| Review AI request | Unit, current tenant, category, priority and original description populated an editable form; no submission before review |
| Create reviewed request | New request #007 appeared Open in the Accounts-filtered queue; success confirmation visible |
| Inspect Manon Petit's ledger after submission | AED 5,000 balance and AED 0 paid unchanged |
| Mobile AI page, 390 × 844 viewport | All input/actions visible through normal page scrolling; document width 390 px, no page-level horizontal overflow |
| Browser error/warning log | No captured warnings/errors in the revised inspected session |

Current screenshots: `overview.png` is the canonical UAE seed, `assistant.png` shows a real payment draft, `accounts-queue.png` shows its reviewed submission, and `mobile.png` shows the revised AI form. The AI and queue screenshots include the two browser-created test requests (six open in total after both submissions); these are deliberately absent from the canonical four-open-request sample. The original interaction table above documents the earlier version and is not presented as a complete rerun of every screen.
