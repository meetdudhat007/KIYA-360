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
| 3 | CRM: leads, contacts, customers, opportunities, tasks (10) | **Done** — records, rules, privacy, conversion; lists with filter dropdowns; every form has an Activity panel (status moves and typed comments) and related lists (a lead's tasks); My Tasks board on Home with a date picker; bell reminders from `manage.py run_scheduler`. 38 tests in all. Customer gained GSTIN; trees use parent links with loop checks. |
| 4 | Inventory and stock: items, warehouses, stock ledger, FIFO valuation (9 + 1 + 3) | **Done** — items with raw materials (main products, Where Used), item groups, brands, price lists and item prices (main products priced from materials plus margin, kept current), warehouses, bins, the stock ledger (FIFO and moving average, no LIFO, no issue beyond stock, no receipt at no cost, cancel by reversal, never edited), product builds with shortage stop and safety-stock warning, Stock Balance report. 50 tests in all. Stock Reservation and Putaway Task arrive with Sales (step 6) and Procurement (step 7), which they depend on. |
| 5 | Finance: chart of accounts, journal, receivables, payables, tax templates (20 + 2) | **Done (core)** — every company gets a full chart of accounts and its default accounts on creation; cost centres, fiscal years; the general ledger engine (balanced postings only, no group accounts, cancel by reversal, never edited; balances, party balances and document outstanding read from it); journal entries with Draft / Pending Approval / Posted / Cancelled; posted documents refuse edits; payment terms and templates (portions make 100%), modes of payment, tax templates by component; Trial Balance and General Ledger reports. 57 tests in all. Sales invoices, credit notes and payments move to step 6, supplier invoices and debit notes to step 7, beside the documents they settle. |
| 6 | Sales: quotation, sales order, delivery note, invoice, credit note, printing (8) | **Done** — enquiry, quotation, sales order, delivery note, sales invoice, credit note and payment, with the Frappe build's lifecycles; one pricing and totals engine (list rates fill only empty rates, discounts 0–100, tax by component); opportunity → quotation → order → delivery → invoice without re-typing, once each, never over-dispatching; dispatch takes stock at cost and books cost of sales (the stock account agrees with the stock ledger); serial numbers one per unit and never delivered twice; invoices post receivable, income and tax (refused if tax has nowhere to go) after a credit check; payments settle invoices from the ledger (no over-allocation, other parties refused, advances held, write-off within tolerance only when asked, cancel puts the debt back); credit notes reduce, close or are held, never cross customers; Paid / Partly Paid / Overdue follow payments and the clock; GST tax-invoice, proposal and plain printing in the browser. 76 tests in all. Stock reservation is not rebuilt yet. |
| 7 | Procurement and supplier management (11 + 4) | **Done** — suppliers (approved before ordering) and groups, sourcing projects, requisitions, RFQs, supplier quotations (their own prices kept), purchase orders (post nothing; move to Partially Received / Completed with receipts), goods receipts (only accepted goods enter stock, gate rejections never; Stock In Hand against Stock Received But Not Billed; putaway task per accepted line), supplier bills (clear the receipt from the ledger, show any difference, supplier's tax recoverable as recorded, freight expensed, whole bill payable; no receipt = expense), debit notes, supplier payments and settlement, scorecards worked out from receipts; quality inspections, templates and non-conformance reports. 86 tests in all. |
| 8 | Manufacturing and MRP: BOM, work orders, product builds (4 + 2) | **Done** — BOMs (no material of itself), work orders (only their item's BOM; Completed takes materials at FIFO and brings the product in at their cost, refused with nothing moved when short; no ledger entry; cancelling puts materials back unless the goods have gone), material plans showing what is short against stock. Product builds were done in step 4. 91 tests in all. Labour and overhead are not costed, as in the Frappe build. |
| 9 | Maintenance, assets, quality (6 + 1 + 5) | Not started |
| 10 | HR (7) | Not started |
| 11 | Business status lifecycle and search, applied across all modules (1 + 1) | Not started |
| 12 | Production hosting on a VPS | Not started |

## Ground rules

- Business rules come from the BRD and the decisions in `.kiya/AI-DECISIONS.md`; the Frappe code shows how they were met, not what they are.
- No sample or dummy records are shipped (owner's instruction).
- Each step ends with its tests passing and the records in `.kiya/` updated.
