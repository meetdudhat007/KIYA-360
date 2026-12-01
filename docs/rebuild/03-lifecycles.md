# Lifecycles of the Frappe build

Every business status and the moves allowed from it, extracted from `business_status/model.py` at commit `142c5cc` (`DEC-063`). The rebuild's `core.lifecycle.Lifecycle` objects must match these.

## Default

Starts at **Draft**.

- Draft → Cancelled, Pending Approval
- Pending Approval → Approved, Cancelled, Rejected
- Approved → Cancelled, In Progress
- Rejected → Draft
- In Progress → Cancelled, Completed, Partially Completed
- Partially Completed → Completed
- Completed → Closed
- Closed → (final)
- Cancelled → (final)

## Lead

Starts at **New Lead**.

- New Lead → Initial Contact, Lost, Not Qualified
- Initial Contact → Lost, Not Qualified, Requirement Pending
- Requirement Pending → Lost, Not Qualified, Requirement Received
- Requirement Received → Lost, Not Qualified, Potential Customer, Qualified
- Qualified → Converted, Lost, Not Qualified
- Potential Customer → Lost, Not Qualified, Qualified
- Converted → (final)
- Not Qualified → (final)
- Lost → (final)

## Opportunity

Starts at **Open**.

- Open → In Negotiation, Lost
- In Negotiation → Lost, Proposal Sent
- Proposal Sent → Lost, Won
- Won → (final)
- Lost → (final)

## Enquiry

Starts at **Received**.

- Received → Declined / Regret, Under Review
- Under Review → Declined / Regret, Feasibility Confirmed
- Feasibility Confirmed → Declined / Regret, Quoted
- Quoted → (final)
- Declined / Regret → (final)

## Quotation

Starts at **Draft**.

- Draft → Pending Approval
- Pending Approval → Draft, Issued / Sent
- Issued / Sent → Accepted, Declined, Expired
- Accepted → Expired, Ordered
- Ordered → (final)
- Expired → (final)
- Declined → (final)

## Sales Order

Starts at **Draft**.

- Draft → Cancelled, Confirmed / Booked
- Confirmed / Booked → Cancelled, In Fulfillment, On Hold
- In Fulfillment → Cancelled, Delivered, On Hold
- On Hold → Cancelled, In Fulfillment
- Delivered → Closed
- Closed → (final)
- Cancelled → (final)

## Delivery Note

Starts at **Draft**.

- Draft → Cancelled, Dispatched / In Transit
- Dispatched / In Transit → Cancelled, Delivered, Return Initiated
- Delivered → Return Initiated
- Return Initiated → (final)
- Cancelled → (final)

## Supplier

Starts at **Prospect / Draft**.

- Prospect / Draft → Under Compliance Review
- Under Compliance Review → Approved / Active, Deactivated / Blacklisted
- Approved / Active → Deactivated / Blacklisted, Suspended / On Hold
- Suspended / On Hold → Approved / Active, Deactivated / Blacklisted
- Deactivated / Blacklisted → (final)

## Sourcing Project

Starts at **Initiated**.

- Initiated → Rejected / Ineligible, Supplier Discovery
- Supplier Discovery → Evaluation / Auditing, Rejected / Ineligible
- Evaluation / Auditing → Qualified, Rejected / Ineligible
- Qualified → (final)
- Rejected / Ineligible → (final)

## Request for Quotation

Starts at **Draft**.

- Draft → Cancelled, Published / Sent
- Published / Sent → Bidding Open, Cancelled
- Bidding Open → Bidding Closed, Cancelled
- Bidding Closed → Cancelled, Evaluated
- Evaluated → (final)
- Cancelled → (final)

## Supplier Quotation

Starts at **Draft / Received**.

- Draft / Received → Under Evaluation
- Under Evaluation → Expired, Rejected, Shortlisted
- Shortlisted → Awarded, Expired, Rejected
- Awarded → (final)
- Rejected → (final)
- Expired → (final)

## Purchase Order

Starts at **Draft**.

- Draft → Cancelled, Pending Approval
- Pending Approval → Approved / Ordered, Cancelled, Draft
- Approved / Ordered → Cancelled, Completed / Closed, On Hold, Partially Received
- Partially Received → Cancelled, Completed / Closed, On Hold
- On Hold → Approved / Ordered, Cancelled
- Completed / Closed → (final)
- Cancelled → (final)

## Goods Receipt

Starts at **Draft / Gate Logged**.

- Draft / Gate Logged → Cancelled, Received in Bay, Rejected at Gate
- Received in Bay → Cancelled, Pending Inspection
- Pending Inspection → Accepted & Staged, Cancelled, Rejected at Gate
- Accepted & Staged → (final)
- Rejected at Gate → (final)
- Cancelled → (final)

## Quality Inspection

Starts at **Pending Inspection**.

- Pending Inspection → Quarantined, Under Testing
- Under Testing → Accepted, Accepted with Concession, Quarantined, Rejected
- Quarantined → Rejected, Under Testing
- Accepted → (final)
- Rejected → (final)
- Accepted with Concession → (final)

## Putaway Task

Starts at **Task Generated**.

- Task Generated → Assigned, Cancelled
- Assigned → Cancelled, Moving
- Moving → Cancelled, Completed / Binned
- Completed / Binned → (final)
- Cancelled → (final)

## Supplier Invoice

Starts at **Draft**.

- Draft → Cancelled, Matched & Approved, On Hold / Variance Pending
- On Hold / Variance Pending → Cancelled, Matched & Approved
- Matched & Approved → Cancelled, Paid in Full, Partially Paid
- Partially Paid → Cancelled, Paid in Full
- Paid in Full → (final)
- Cancelled → (final)

## Credit Note

Starts at **Draft**.

- Draft → Cancelled, Pending Approval
- Pending Approval → Cancelled, Draft, Issued
- Issued → Cancelled
- Cancelled → (final)

## Debit Note

Starts at **Draft**.

- Draft → Cancelled, Pending Approval
- Pending Approval → Cancelled, Draft, Issued
- Issued → Cancelled
- Cancelled → (final)

## Payment Entry

Starts at **Draft**.

- Draft → Cancelled, Pending Bank Authorization
- Pending Bank Authorization → Cancelled, Disbursed / Cleared, Rejected / Bounced
- Disbursed / Cleared → Cancelled
- Rejected / Bounced → (final)
- Cancelled → (final)

## Supplier Scorecard

Starts at **Period Open**.

- Period Open → Calculating
- Calculating → Published / Rated
- Published / Rated → Archived
- Archived → (final)

## Asset

Starts at **Registered**.

- Registered → Commissioned / Operational, Scrapped
- Commissioned / Operational → Decommissioned, Degraded / Limited, Under Maintenance
- Under Maintenance → Commissioned / Operational, Decommissioned, Degraded / Limited
- Degraded / Limited → Decommissioned, Under Maintenance
- Decommissioned → Scrapped
- Scrapped → (final)

## Service Contract

Starts at **Draft**.

- Draft → Active / In Coverage, Voided / Terminated
- Active / In Coverage → Expired, Expiring Soon, Voided / Terminated
- Expiring Soon → Expired, Voided / Terminated
- Expired → (final)
- Voided / Terminated → (final)

## Service Dispatch

Starts at **Unassigned**.

- Unassigned → Assigned
- Assigned → Dispatched / En Route, Reassigned, Rescheduled
- Dispatched / En Route → On Site, Reassigned, Rescheduled
- On Site → Rescheduled, Work Started
- Work Started → (final)
- Reassigned → Assigned
- Rescheduled → Assigned

## Service Request

Starts at **Logged / Open**.

- Logged / Open → Cancelled, Triaged
- Triaged → Cancelled, Dispatched / Scheduled, Resolved
- Dispatched / Scheduled → Cancelled, Work In Progress
- Work In Progress → Resolved
- Resolved → Closed
- Closed → (final)
- Cancelled → (final)

## Field Work Order

Starts at **Scheduled**.

- Scheduled → Cancelled, In Progress
- In Progress → Cancelled, Pending Parts / On Hold, Work Complete
- Pending Parts / On Hold → Cancelled, In Progress
- Work Complete → Cancelled, Customer Signed Off
- Customer Signed Off → Cancelled, Closed
- Closed → (final)
- Cancelled → (final)

## Work Order

Starts at **Not Started**.

- Not Started → Cancelled, In Process
- In Process → Cancelled, Completed, Stopped
- Stopped → Cancelled, In Process
- Completed → Cancelled
- Cancelled → (final)

## Product Build

Starts at **Draft**.

- Draft → Built, Cancelled
- Built → Cancelled
- Cancelled → (final)

## Journal Entry

Starts at **Draft**.

- Draft → Cancelled, Pending Approval, Posted
- Pending Approval → Cancelled, Draft, Posted
- Posted → Cancelled
- Cancelled → (final)

## Sales Invoice

Starts at **Draft**.

- Draft → Cancelled, Pending Approval, Posted / Unpaid
- Pending Approval → Cancelled, Draft, Posted / Unpaid
- Posted / Unpaid → Cancelled, Overdue, Paid, Partly Paid
- Partly Paid → Cancelled, Overdue, Paid
- Overdue → Cancelled, Paid, Partly Paid
- Paid → Cancelled, Overdue, Partly Paid, Posted / Unpaid
- Cancelled → (final)

## Leave Allocation

Starts at **Draft**.

- Draft → Allocated, Cancelled
- Allocated → Cancelled
- Cancelled → (final)

## Leave Application

Starts at **Draft**.

- Draft → Cancelled, Pending Approval
- Pending Approval → Approved, Draft, Rejected
- Approved → Cancelled
- Rejected → Draft
- Cancelled → (final)

