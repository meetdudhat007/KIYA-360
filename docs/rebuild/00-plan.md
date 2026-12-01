# Rebuild plan — Django + Next.js + MySQL

Decided 18 November 2026 (`DEC-063`). The owner chose Django for the server, Next.js for the screens and MySQL for the database, and asked for Frappe to be removed straight away. The Frappe build is in git history at commit `142c5cc`; it is the reference for every rule below, not code to copy.

## What "done" means for a module

A module is rebuilt when:

1. Every record type it had in [01-frappe-inventory.md](01-frappe-inventory.md) exists as a Django model with the same fields, or a recorded reason why not.
2. Every check for it in [02-proven-behaviour.md](02-proven-behaviour.md) passes as a Django test.
3. Its list and form screens work in the Next.js app, and its printed documents match the client's layouts (`DEC-061`, `DEC-062`).

## Order

Each step depends on the ones before it. The number of Frappe record types is in brackets.

| Step | Module | Status |
| --- | --- | --- |
| 1 | Foundation: sign-in, roles, Company, shared record fields, document numbering | **Done** |
| 2 | Platform masters: branches, business units, divisions, departments, designations, locations, employees, units and conversions, incoterms, terms and conditions (12) | **Done** — 20 tests in all; generic list and form screens (`DEC-064`). Not carried: the Location map field (latitude and longitude hold the point). |
| 3 | CRM: leads, contacts, customers, opportunities, tasks (10) | **3a done** — records, rules and generic screens: lead stages and stage details, privacy and sharing, people as contacts, search by any word, conversion, tasks private to their maker; 35 tests in all. Customer gained a GSTIN field for invoices (`DEC-061`). Trees are parent links with loop checks instead of Frappe's nested sets. **3b to do:** the lead page layout (people beside, tasks panel, typed comments), the lead list's filter dropdowns, the My Tasks board on Home, and bell reminders, which need the background scheduler. |
| 4 | Inventory and stock: items, warehouses, stock ledger, FIFO valuation (9 + 1 + 3) | Not started |
| 5 | Finance: chart of accounts, journal, receivables, payables, tax templates (20 + 2) | Not started |
| 6 | Sales: quotation, sales order, delivery note, invoice, credit note, printing (8) | Not started |
| 7 | Procurement and supplier management (11 + 4) | Not started |
| 8 | Manufacturing and MRP: BOM, work orders, product builds (4 + 2) | Not started |
| 9 | Maintenance, assets, quality (6 + 1 + 5) | Not started |
| 10 | HR (7) | Not started |
| 11 | Business status lifecycle and search, applied across all modules (1 + 1) | Not started |
| 12 | Production hosting on a VPS | Not started |

## Ground rules

- Business rules come from the BRD and the decisions in `.kiya/AI-DECISIONS.md`; the Frappe code shows how they were met, not what they are.
- No sample or dummy records are shipped (owner's instruction).
- Each step ends with its tests passing and the records in `.kiya/` updated.
