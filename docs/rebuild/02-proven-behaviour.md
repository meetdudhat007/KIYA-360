# Behaviour the Frappe build proved

The 200 runtime acceptance checks and 44 structural tests the Frappe build passed at commit `142c5cc` (`DEC-063`). Each title states a business rule the rebuild must keep; the code behind each is in `backend/knit360_core/knit360_core/acceptance.py` at that commit.

## A. Install

- Every KNIT 360 doctype is installed and loadable
- No ERPNext app is installed
- Every doctype's controller class can be instantiated

## B. Masters

- Every Link field points at a doctype that exists
- Tree masters carry working nested-set columns
- No Link column holds a value with no master behind it

## C. Lifecycle

- Every registered lifecycle matches its doctype's field options
- The status field is read-only on every governed doctype
- A legal transition moves the status and writes a log
- An illegal transition is refused
- A status that is not in the lifecycle is refused
- allowed_next offers only legal targets

## D. Customer to Cash

- A lead entered on the Lead form starts at New
- A lead moves through the client's stages one step at a time
- Stage Detail offers only the current stage's steps, and clears when the stage moves
- The lead list's search box finds a lead by any of its words, in any order
- A lead needs an organization name and at least one person
- Each person detail is a lead-list column listing every person
- A lead's people are in the Contacts list from its first save
- Conversion makes a contact for every person, the first one primary
- A lead converts to a customer and an opportunity
- An opportunity becomes a quotation carrying its value
- Quotation lines compute an amount and a total
- A discount outside 0-100 is refused
- A sales order totals with the same engine as the quotation
- Every document that prices its lines can state a total

## E. Ledger

- A company gets a complete chart of accounts
- A company created the ordinary way gets its own books
- A balanced journal entry posts and the ledger agrees
- An unbalanced journal entry is refused before it is saved
- A posting to a group account is refused
- Cancelling a posted entry reverses it to nil
- The trial balance balances
- A sales invoice posts a receivable and reports it outstanding

## F. Guards

- Frappe's own Submit cannot bypass the lifecycle
- The ledger is the only module that writes GL entries
- A submitted document refuses after-the-fact edits

## G. Desk

- Every workspace exists and is visible
- Every workspace link points at an installed doctype
- Every chart and card exists and renders a figure
- No other vendor's advertising reaches the user
- The requirement coverage report runs and adds up
- Count charts are not formatted as currency
- A chart whose label and name differ would render blank

## H. Desk actions

- next_steps tells the Desk what each move will do
- Conversion is offered only to a Qualified lead, with a reason otherwise
- An action declares the status it reaches on its own
- The /knit360 page is gone; leads are entered on the Lead form only

## I. HR leave

- An allocation grants a balance through the ledger
- An approved application consumes the balance
- A balance is derived from the ledger, never stored
- Applying for more than the balance is refused
- A leave type may permit a negative balance
- Holidays are not counted as leave
- A half day counts as half a day
- Cancelling an allocation reverses it to nil
- A ledger entry cannot be edited or deleted
- Two allocations for the same period are refused
- Overlapping approved leave is refused
- A rejected application never reaches the ledger
- The leave ledger is the only module that writes entries

## J. Tax and the supplier's bill

- A company's tax accounts are a liability and an asset
- Tax posts to a tax account, never to round-off
- A tax component may name the account it posts to
- Tax with nowhere to post is refused, not guessed
- A supplier's bill totals goods, freight and tax
- A supplier's tax figure is recorded, not recalculated

## K. Numbering

- No document type is named from the shared counter
- Two document types number independently
- A document number carries its own year
- No ledger entry points at a document that is not there

## L. Search

- Every document is in the index
- A new document is findable by its number straight away
- A part of a number finds the document
- A document is findable by what is on it, not only its number
- A renamed document is findable by its new number, not its old
- A deleted document leaves no result behind
- An index row cannot be written by hand
- A ledger row does not outrank the document it came from

## M. Settlement

- A receipt settles an invoice and reaches the ledger
- A part payment leaves the rest owing, and says so
- What is owed is read from the ledger, not from a stored total
- Allocating more than is owed is refused, not quietly capped
- A payment cannot allocate more than it is worth
- An overpayment is held for the party, not added to the invoice
- One payment settles several invoices
- A payment cannot settle another party's invoice
- Money cannot move through an account that is not bank or cash
- Cancelling a payment puts the debt back
- A small residue is written off only when asked
- A residue larger than the tolerance is not written off

## N. Stock

- A receipt raises the stock and carries its value
- The stock held is derived, and stored nowhere
- A dispatch reduces the stock and costs what it cost
- FIFO costs the oldest stock first
- Weighted average costs the blend instead
- LIFO is not offered at all
- Issuing more than is held is refused
- Stock received at no cost is refused
- Goods turned away at the gate never enter stock
- Only what was accepted is put away
- Cancelling a movement reverses it rather than deleting it
- A stock movement cannot be edited or deleted
- The accounts agree with the stock ledger
- The stock ledger is the only module that writes movements

## O. Pricing

- A rate nobody typed comes from the price list
- A rate somebody typed is never overwritten
- A price that has expired is not used
- A price that has not started yet is not used
- Where two prices apply, the later decision wins
- The unit of measure decides which price applies
- A sale will not be priced from a buying list
- A disabled price list is refused rather than used
- The document records which list it priced from
- A supplier's own quoted price is left alone
- No document lets a person type the list rate

## P. Procure to Pay

- A supplier's bill creates the payable
- The bill clears what the receipt could not value
- A bill above the receipt shows the difference
- A bill below the receipt shows the difference too
- A bill with no receipt is an expense outright
- Tax the supplier billed is recoverable, so it is an asset
- Freight is expensed, and says so
- The whole bill is payable, tax and freight included
- Paying a supplier settles the bill
- Paying a bill in full closes it
- A purchase order posts nothing
- Cancelling a bill reverses it rather than deleting it
- The buying ledger balances

## Q. Credit Control

- What a customer owes is read from the ledger
- A payment gives the headroom back
- An invoice over the limit is refused
- An invoice within the limit goes through
- A blank limit is no limit, not a limit of nothing
- A customer on hold is refused whatever they owe
- Confirming an order checks the credit too
- An advance counts against what is owed

## R. Returns

- A credit note reduces what the invoice owes
- A credit note for the whole invoice closes it
- A credit note larger than the invoice is refused
- A credit note cannot cross to another customer's invoice
- A credit note naming no invoice is money owed to the customer
- What was given back has its own account
- Tax charged on the sale is given back with it
- A debit note reduces what we owe the supplier
- What went back has its own account too
- A debit note cannot cross to another supplier's bill
- Cancelling a credit note puts the debt back
- A return note with no lines is refused

## S. Printing

- Every document type has a format of its own
- An invoice prints as a document, not a field dump
- Tax prints component by component
- A sales order prints like the tax invoice, with the company's bank
- A delivery note carries no money at all
- The letterhead is built from the company's own details
- A quotation prints as a proposal, with the company's introduction and terms
- A letterhead somebody edited by hand is left alone
- Every format draws from a shared layout

## T. Order to invoice

- An accepted quotation becomes a sales order at the agreed price
- A quotation not yet accepted cannot be ordered
- A confirmed order becomes a delivery note for what is still to go
- Dispatching more than the order has outstanding is refused
- A dispatch becomes an invoice at the order's price, once only

## U. Production

- Completing production uses the materials and brings in the finished goods
- Production cannot use materials that are not in stock
- A work order cannot use another item's BOM
- Cancelling production puts the materials back, unless the goods have gone
- Production moves stock but not the accounts

## V. After-sale service

- A furnace dispatched with its serial number becomes an installed unit
- A serial-tracked item cannot leave without one serial number per unit
- The same serial number cannot be delivered twice
- Commissioning needs a date and drafts the maker's warranty
- Cover is judged on the day the fault was reported
- A request against another customer's unit is refused
- Spare parts used on a repair leave stock, warranty parts charged to warranty
- A job needs its hours to be complete and a signature to be signed off
- Only billable lines reach the service invoice, at the price list's rate
- A billed repair cannot be cancelled until its invoice is
- A planned visit moves the next due date on
- A contract past its end date is marked Expired by the daily job
- A unit's history shows its whole life
- A dispatch cannot be cancelled once its unit is in service
- The accounts still agree with the stock after production and repairs

## W. Lead access

- The assigned employee can change a lead; everyone above them can only read it
- Others With Access gives exactly Read Only or Read & Write
- Reassigning a lead, or changing a manager, moves its access
- A sales login sees only the leads it created or was given
- Someone who may only read a lead cannot move its status
- Access waits for a login, and ends when the employee leaves
- A reporting line cannot loop back on itself

## Y. Lead tasks

- A task is its creator's alone, and a lead lists only its own
- A task can be set only on a lead the user can open
- The bell reminds a task's creator once, when it falls due, and never for a done one

## X. Product grouping

- A main product lists its raw materials and counts them
- A group refuses itself, a repeated line, a nil count and a loop
- Where Used lists every product, counting through sub-groups
- A product's price is material cost plus margin, and follows its raw materials
- Building a product takes its raw materials out and puts the product in
- A build short of stock is stopped, naming what is missing
- A build that leaves a raw material below safety stock warns and goes ahead

## Structural tests

- `api/test_c2c_contract.py::test_named_doctypes_exist`
- `api/test_c2c_contract.py::test_named_doctypes_have_a_registered_lifecycle`
- `api/test_c2c_contract.py::test_conversion_target_status_is_in_the_lead_lifecycle`
- `business_status/test_business_status.py::test_matrix_matches_architecture_diagram`
- `business_status/test_business_status.py::test_every_state_has_a_transition_entry`
- `business_status/test_business_status.py::test_every_target_is_a_known_state`
- `business_status/test_business_status.py::test_terminal_states_have_no_exits`
- `business_status/test_business_status.py::test_no_state_is_both_draft_and_submitted_backed`
- `business_status/test_business_status.py::test_every_state_has_a_docstatus`
- `business_status/test_business_status.py::test_cancelling_before_approval_stays_a_draft`
- `business_status/test_business_status.py::test_cancelling_after_approval_reverses`
- `business_status/test_business_status.py::test_post_approval_states_share_one_docstatus`
- `business_status/test_business_status.py::test_unknown_status_rejected`
- `business_status/test_business_status.py::test_unregistered_doctype_gets_the_default`
- `business_status/test_business_status.py::test_registered_doctypes_get_their_own`
- `business_status/test_business_status.py::test_initial_state_is_a_state`
- `business_status/test_business_status.py::test_targets_are_known_states`
- `business_status/test_business_status.py::test_every_state_has_a_docstatus`
- `business_status/test_business_status.py::test_docstatus_categories_do_not_overlap`
- `business_status/test_business_status.py::test_lead_happy_path_matches_dr_c2c_001`
- `business_status/test_business_status.py::test_opportunity_happy_path_matches_dr_c2c_002`
- `business_status/test_business_status.py::test_non_submittable_lifecycles_never_leave_docstatus_zero`
- `business_status/test_business_status.py::test_lifecycles_reject_each_others_states`
- `finance/test_finance_structure.py::test_every_doctype_has_a_controller_module`
- `finance/test_finance_structure.py::test_every_doctype_folder_is_a_package`
- `finance/test_finance_structure.py::test_chart_uses_only_declared_account_types`
- `finance/test_finance_structure.py::test_chart_gives_leaf_accounts_a_type`
- `finance/test_finance_structure.py::test_company_defaults_exist_in_the_chart`
- `finance/test_finance_structure.py::test_company_declares_every_default_field`
- `finance/test_finance_structure.py::test_posting_doctypes_are_submittable_and_may_submit`
- `finance/test_finance_structure.py::test_every_lifecycle_state_maps_to_a_docstatus`
- `finance/test_finance_structure.py::test_the_ledger_is_the_only_writer_of_gl_entries`
- `platform/test_platform_doctypes.py::test_json_is_valid_and_named`
- `platform/test_platform_doctypes.py::test_field_order_matches_fields`
- `platform/test_platform_doctypes.py::test_no_duplicate_fieldnames`
- `platform/test_platform_doctypes.py::test_autoname_and_title_fields_exist`
- `platform/test_platform_doctypes.py::test_brd_requirement_inventory_is_intact`
- `platform/test_platform_doctypes.py::test_every_proven_requirement_exists`
- `platform/test_platform_doctypes.py::test_every_doctype_declares_how_it_is_named`
- `platform/test_platform_doctypes.py::test_every_link_has_options`
- `platform/test_platform_doctypes.py::test_link_targets_are_bare_frappe_safe`
- `platform/test_platform_doctypes.py::test_modules_are_declared`
- `platform/test_platform_doctypes.py::test_every_field_is_traceable`
- `platform/test_platform_doctypes.py::test_status_field_options_match_the_registered_lifecycle`
