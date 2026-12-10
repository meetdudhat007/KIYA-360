# UI parity with the Frappe build

The owner's instruction (10 December 2026): keep Django + Next.js + MySQL, and make the screens look and work exactly as the Frappe build did, with every change the owner asked for there.

Sources checked: every owner message in this project's sessions (5 transcripts), `.kiya/AI-DECISIONS.md` (DEC-044 to DEC-062), and the Frappe app at commit `142c5cc` (`backend/knit360_core`, kept locally as reference and git-excluded). The Frappe build runs locally as the visual reference: `knit-bench` container, http://knit360.localhost:8000.

## How: reuse Frappe's own look (`DEC-066`)

Frappe's framework is MIT-licensed (`apps/frappe/LICENSE`, Frappe 15.121.1). Its compiled Desk stylesheet, its icon sprite and its Inter font may be reused with the licence notice kept. The Next.js screens render Frappe's own page structure and class names on top of that stylesheet, so the look is the same by construction, not by imitation. No ERPNext (GPL) code is used.

## What the Django version is missing

Status: see **Progress** at the end; a line not listed there is still Missing.

### Shell (Frappe Desk)

| # | Item | Source |
| --- | --- | --- |
| S1 | Top bar: logo, search bar, bell, user menu; breadcrumbs | Frappe Desk |
| S2 | Left sidebar of workspaces with icons: KNIT 360, Platform, CRM, Sales, Finance, Tax, Procurement, Supplier Management, Inventory, Warehouse, MRP, Manufacturing, Quality, Asset Management, Maintenance, HR, Business Status | `desk.py` |
| S3 | Workspace pages: shortcuts, charts, number cards, cards of links grouped per module (Finance: Ledger / Receivables / Payables; Inventory: Stock / Movements; HR: People / Leave / Calendar) | `desk.py` |
| S4 | Home workspace "KNIT 360": shortcuts Leads, Sales Orders, Sales Invoices | `desk.py` |
| S5 | Charts: Leads by Status, Opportunities by Status, Opportunity Value by Status, Quotations by Status, Sales Orders by Status, Invoiced Value by Month, Invoices by Status, Purchase Orders by Status | `dashboards.py` |
| S6 | Number cards: Open Leads, Open Opportunities, Pipeline Value, Quotations Awaiting Reply, Unpaid Invoices, Amount Outstanding | `dashboards.py` |
| S7 | CRM workspace: My Tasks for one day with the standard date picker, tick to mark done, organization / lead link opens the lead | DEC-058, DEC-059, `tasks.bundle.js` |
| S8 | No Frappe branding anywhere; KNIT 360 logo | owner, `branding.py` |

### Every list

| # | Item | Source |
| --- | --- | --- |
| L1 | Frappe list layout: title, Add button, gear menu, filter and sort, paging 20 / 100 / 500, row tick boxes, status pills | Frappe Desk |
| L2 | List Settings (choose columns) as its own button beside Add, gear in place of three dots; per-user columns; the settings list scrolls | DEC-051, DEC-059 |
| L3 | Each column as wide as what it holds; first column takes the rest; header stays in view | DEC-056 |
| L4 | CRM lists: no sidebar, no Customize, no Toggle Sidebar | DEC-057, DEC-059 |
| L5 | Report view with per-user columns | DEC-045 |

### Every form

| # | Item | Source |
| --- | --- | --- |
| F1 | Frappe form layout: title with status pill, Save, sections with bold headings, two columns, tabs | Frappe Desk |
| F2 | Field descriptions behind a transparent "i" icon, not under the field | DEC-045, DEC-046, `field_help.bundle.js` |
| F3 | One button per legal status move | `business_status.bundle.js` |
| F4 | Activity and comments at the bottom; Print; Email | Frappe Desk |
| F5 | Customer page lists all its contacts | DEC-049, `knit_360_customer.js` |
| F6 | Item: counts update as lines change; Where Used | DEC-054, `knit_360_item.js` |
| F7 | Item Price: worked-out price shown as margin or list changes | DEC-054, `knit_360_item_price.js` |
| F8 | Asset: service history on the form | `knit_360_asset.js` |

### Lead (and Contact)

| # | Item | Source |
| --- | --- | --- |
| C1 | Form: "Organization Information" section first, Organization Name first and as title; Company; no Territory | DEC-045 |
| C2 | People as blocks of ordinary fields in two columns (Person Name, Designation, Department / Email, Phone, one-line Address), "Add new contact" button at the bottom; no table | DEC-046, DEC-059 |
| C3 | Assignment section: Assigned To dropdown; others with access as dropdowns of employee and Read Only / Read & Write; no table, no radio buttons | DEC-048 |
| C4 | No tags, likes or follow on the lead page | owner 3 Nov |
| C5 | Tasks panel to the right of Activity: date, time, type, description; only this lead's tasks | DEC-058 |
| C6 | Comment with a type (Call, Email, ...) logged in Activity with date and time | DEC-059 |
| C7 | Lead list: Organization Name first column; all people and their contacts in one cell; no likes | DEC-045, DEC-047 |
| C8 | Lead list filter bar: one search box over every word, then Business Status, Stage Detail, Assigned To dropdowns | DEC-053 |
| C9 | Lead list: created date as 31-10-2026, full date and time on hover | DEC-055 |
| C10 | Contact list and page laid out like the lead's | DEC-059 |

### Other

| # | Item | Source |
| --- | --- | --- |
| O1 | Sending documents by email from the default address omchaudhari2627@gmail.com (the owner enters the mail password) | owner 7 Oct |
| O2 | BRD requirement coverage report | `knit_360_requirement_coverage` report |
| O3 | Business Status Log list | `desk.py` |

## Progress — 10 December 2026

The look now comes from Frappe's own files, copied under `frontend/public/assets/frappe` with Frappe's MIT `LICENSE`: the desk, website, login and report stylesheets, the Timeless and Espresso icon sprites, the Inter and Font Awesome fonts, and the empty-state pictures. Tailwind is removed. Charts use `frappe-charts` 2.0.0-rc27 and reports `frappe-datatable` 1.20.7, the versions Frappe 15.121.1 ships.

Layouts come from the old DocTypes: `manage.py import_frappe_layout backend/knit360_core/knit360_core` writes `backend/core/frappe_layout.json` (105 DocTypes: tabs, sections, columns, labels, descriptions, list columns, standard filters, sort, title field, and each status flow's happy path and locking statuses). Fields the old DocTypes had but Django does not are listed under `not_copied` in that file.

| # | Status | Note |
| --- | --- | --- |
| S1 | Done | Frappe navbar: logo, breadcrumbs, search (Ctrl + G), notifications, Help (About only; "Frappe Support" was hidden), user menu (Reload, Toggle Full Width, Log out). |
| S2 | Done, one gap | Every workspace with its icon, from `core/desk.py`. Business Status is missing: Django has no Business Status Log list yet (O3). |
| S3, S4 | Done | Shortcuts and link cards as `desk.py` built them. |
| S5, S6 | Done | Charts and number cards as `dashboards.py`; the old business status is the record's `status`. |
| S7 | Missing | CRM workspace My Tasks. |
| S8 | Done | KNIT 360 logo and name; no Frappe branding. |
| L1 | Done | Frappe list markup: ID and standard filters, Filter (equals) and sort, count, 20 / 100 / 500 / 2500 and Load More, tick boxes with Actions → Delete, Draft / Submitted / Cancelled pills, sidebar Assigned To / Created By counts. |
| L2 | Missing | List Settings button and per-user columns. |
| L3, L4 | Done | CRM lists sized as `crm_lists.bundle.js`, gear menu; lead list without sidebar. |
| L5 | Missing | Report view. |
| F1 | Done | Frappe form markup from each old DocType: tabs, sections (collapsible), columns, controls, grid with row editing, sidebar (edited / created), Not Saved / Draft / Submitted / Cancelled indicator, Ctrl + S. |
| F2 | Done | Lead fields show descriptions behind the outline "i". |
| F3 | Done | Next status as the primary button, the others beside it; a locking move asks to confirm and an ending move asks for an optional reason, kept in the status history. |
| F4 | Partly | Activity timeline and comments, Print. Email is O1. |
| F5–F8 | Partly | Contacts, Where Used and service history show as sections from the server's panels, not yet where the old forms placed them. |
| C1 | Done | From the old Lead DocType. |
| C6 | Done | Lead comment type beside the Comments heading, in bold above the text, with date and time. |
| C2–C5, C7–C10 | Missing | Lead person blocks, access dropdowns, tasks panel, lead list cells and filter bar, Contact layout. |
| O1–O3 | Missing | |

Not copied on purpose: the login page's "Forgot Password?" and "Login with Email Link", because nothing behind them exists yet.
