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
