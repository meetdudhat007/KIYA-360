# Frappe build inventory

Every record type the Frappe build had on 18 November 2026 (commit `142c5cc`), generated from its DocType files before Frappe was removed (`DEC-063`). It is the parity list for the rebuild: each record type, its fields, and the requirement each field traces to. The code itself stays readable in git history at that commit.

107 record types in 18 modules.

## Asset Management

### KNIT 360 Asset (record)

Naming: `AST-.YYYY.-.####`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `asset_name` Asset Name / Model | Data |  | yes | FR-AST-001 / FR-AST-002 / FR-AST-003 |
| `asset_identifier` Asset / Machine Identifier | Data |  |  | FR-AST-001 / FR-AST-002 / FR-AST-003 |
| `item_code` Item | Link | KNIT 360 Item |  | FR-AST-001 / FR-AST-002 / FR-AST-003 |
| `serial_number` Serial Number | Data |  |  | FR-AST-001 / FR-AST-002 / FR-AST-003 |
| `company` Company | Link | KNIT 360 Company | yes | FR-AST-001 / FR-AST-002 / FR-AST-003 |
| `customer` Customer | Link | KNIT 360 Customer |  | FR-AST-001 / FR-AST-002 / FR-AST-003 |
| `parent_asset` Parent Equipment | Link | KNIT 360 Asset |  | FR-AST-001 / FR-AST-002 / FR-AST-003 |
| `iot_identifier` MAC / IoT Identifier | Data |  |  | FR-AST-001 / FR-AST-002 / FR-AST-003 |
| `commissioning_date` Commissioning Date | Date |  |  | FR-AST-001 / FR-AST-002 / FR-AST-003 |
| `knit360_business_status` Business Status | Select | Registered / Commissioned / Operational / Under Maintenance / Degraded / Limited |  | FR-AST-001 / FR-AST-002 / FR-AST-003 |
| `delivery_note` Delivered On | Link | KNIT 360 Delivery Note |  | FR-AST-001 / FR-SALES-005 |
| `sales_order` Sales Order | Link | KNIT 360 Sales Order |  | FR-AST-001 / FR-SALES-003 |
| `site_address` Installation Site Address | Small Text |  |  | FR-AST-001 / FR-AST-002 / FR-AST-003 |
| `site_contact_person` Site Contact Person | Data |  |  | FR-AST-001 / FR-AST-002 / FR-AST-003 |
| `operating_parameters` Operating Parameters | Text |  |  | FR-AST-001 / FR-AST-002 / FR-AST-003 |
| `service_history` Service History | HTML |  |  |  |

## Business Status

### KNIT 360 Business Status Log (record)

Naming: `hash`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `reference_doctype` Reference Doctype | Link | DocType | yes |  |
| `reference_name` Reference Name | Dynamic Link | reference_doctype | yes |  |
| `transitioned_by` Transitioned By | Link | User | yes |  |
| `transitioned_at` Transitioned At | Datetime |  | yes |  |
| `from_status` From Status | Data |  | yes |  |
| `to_status` To Status | Data |  | yes |  |
| `from_docstatus` From Docstatus | Int |  |  |  |
| `to_docstatus` To Docstatus | Int |  |  |  |
| `reason` Reason | Small Text |  |  |  |

## CRM

### KNIT 360 Contact (record)

Naming: `CON-.YYYY.-.####`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `contact_name` Contact Name | Data |  | yes | FR-CRM-004 |
| `organization_name` Organization | Data |  |  | FR-CRM-004 |
| `customer` Customer | Link | KNIT 360 Customer |  | FR-CRM-004 |
| `lead` Lead | Link | KNIT 360 Lead |  | FR-CRM-004 / FR-CRM-001 |
| `is_primary` Is Primary Contact | Check |  |  | FR-CRM-004 |
| `email` Email | Data | Email |  | FR-CRM-004 |
| `phone` Phone | Data | Phone |  | FR-CRM-004 |
| `designation` Designation | Data |  |  | FR-CRM-004 |
| `department` Department | Data |  |  | FR-CRM-004 |

### KNIT 360 Customer (record)

Naming: `field:customer_name`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `customer_name` Customer Name | Data |  | yes | FR-CRM-003 / FR-CRM-004 / FR-PADM-1.4.1 |
| `company` Company | Link | KNIT 360 Company | yes | FR-CRM-003 / FR-CRM-004 / FR-PADM-1.4.1 |
| `customer_type` Customer Type | Data |  |  | FR-CRM-003 / FR-CRM-004 / FR-PADM-1.4.1 |
| `default_currency` Default Currency | Link | Currency |  | FR-CRM-003 / FR-CRM-004 / FR-PADM-1.4.1 |
| `territory` Territory | Link | KNIT 360 Territory |  | FR-CRM-003 / FR-CRM-004 / FR-PADM-1.4.1 |
| `email` Email | Data | Email |  | FR-CRM-003 / FR-CRM-004 / FR-PADM-1.4.1 |
| `phone` Phone | Data | Phone |  | FR-CRM-003 / FR-CRM-004 / FR-PADM-1.4.1 |
| `address` Address | Small Text |  |  | FR-CRM-003 / FR-CRM-004 / FR-PADM-1.4.1 |
| `customer_group` Customer Group | Link | KNIT 360 Customer Group |  | FR-PADM-1.4.1 |
| `default_price_list` Default Price List | Link | KNIT 360 Price List |  | FR-SALES-004 |
| `credit_limit` Credit Limit | Currency |  |  | FR-FIN-003 / FR-SALES-003 |
| `credit_hold` On Credit Hold | Check |  |  | FR-FIN-003 / FR-SALES-003 |
| `contacts_html` Contacts | HTML |  |  |  |

### KNIT 360 Customer Group (record)

Naming: `field:customer_group_name`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `customer_group_name` Customer Group | Data |  | yes | FR-PADM-1.4.1 |
| `parent_customer_group` Parent | Link | KNIT 360 Customer Group |  | FR-PADM-1.4.1 |
| `is_group` Is Group | Check |  |  | FR-PADM-1.4.1 |
| `lft` lft | Int |  |  | FR-PADM-1.4.1 |
| `rgt` rgt | Int |  |  | FR-PADM-1.4.1 |
| `old_parent` Old Parent | Data |  |  | FR-PADM-1.4.1 |
| `default_price_list` Default Price List | Link | KNIT 360 Price List |  | FR-SALES-004 |

### KNIT 360 Lead (record)

Naming: `LEAD-.YYYY.-.####`
Roles: Sales Manager, Sales User, System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `organization_name` Organization Name | Data |  | yes | FR-CRM-001 |
| `person_names` Person Name | Small Text |  |  | FR-CRM-001 |
| `designations` Designation | Small Text |  |  | FR-CRM-004 |
| `phones` Phone | Small Text |  |  | FR-CRM-001 |
| `emails` Email | Small Text |  |  | FR-CRM-001 |
| `departments` Department | Small Text |  |  | FR-CRM-004 |
| `lead_source` Lead Source | Data |  |  | FR-CRM-001 |
| `company` Company | Link | KNIT 360 Company | yes | FR-CRM-001 |
| `territory` Assigned Territory | Link | KNIT 360 Territory |  | FR-CRM-001 |
| `knit360_business_status` Business Status | Select | New Lead / Initial Contact / Requirement Pending / Requirement Received / Qualif |  | FR-CRM-001 |
| `stage_detail` Stage Detail | Select |  / WhatsApp Sent / Email Sent / Cold Call / Introductory Meeting / Courtesy Meet |  | FR-CRM-001 |
| `contact_editor` Contacts | HTML |  |  |  |
| `contact_persons` Contact Persons | Table | KNIT 360 Lead Person | yes | FR-CRM-001 |
| `address` Address | Data |  |  | FR-CRM-001 |
| `assigned_to` Assigned To | Link | KNIT 360 Employee |  | FR-PADM-1.3.6 |
| `lead_access` Others With Access | Table | KNIT 360 Lead Access |  | FR-PADM-1.2.3 |
| `access_editor` Others With Access | HTML |  |  |  |
| `access_summary` Who Can Open This Lead | HTML |  |  |  |
| `estimated_requirement` Estimated Requirement | Small Text |  |  | FR-CRM-001 |
| `converted_customer` Converted Customer | Link | KNIT 360 Customer |  | FR-CRM-001 |
| `converted_opportunity` Converted Opportunity | Link | KNIT 360 Opportunity |  | FR-CRM-001 |
| `search_keywords` Search Keywords | Long Text |  |  | FR-CRM-001 |

### KNIT 360 Lead Access (child table)


| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `employee` Employee | Link | KNIT 360 Employee | yes | FR-PADM-1.3.6 |
| `access` Access | Select | Read Only / Read & Write | yes | FR-PADM-1.2.3 |

### KNIT 360 Lead Person (child table)


| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `person_name` Person Name | Data |  | yes | FR-CRM-001 |
| `designation` Designation | Data |  |  | FR-CRM-004 |
| `department` Department | Data |  |  | FR-CRM-004 |
| `email` Email | Data | Email |  | FR-CRM-001 |
| `phone` Phone | Data | Phone |  | FR-CRM-001 |
| `address` Address | Data |  |  | FR-CRM-001 |
| `contact` Contact | Link | KNIT 360 Contact |  | FR-CRM-004 |

### KNIT 360 Opportunity (record)

Naming: `OPP-.YYYY.-.####`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `title` Opportunity Title | Data |  | yes | FR-CRM-002 / FR-CRM-006 |
| `customer` Customer | Link | KNIT 360 Customer | yes | FR-CRM-002 / FR-CRM-006 |
| `company` Company | Link | KNIT 360 Company | yes | FR-CRM-002 / FR-CRM-006 |
| `source_lead` Source Lead | Link | KNIT 360 Lead |  | FR-CRM-002 / FR-CRM-006 |
| `expected_closing_date` Expected Closing Date | Date |  |  | FR-CRM-002 / FR-CRM-006 |
| `currency` Currency | Link | Currency |  | FR-CRM-002 / FR-CRM-006 |
| `estimated_deal_value` Estimated Deal Value | Currency | currency |  | FR-CRM-002 / FR-CRM-006 |
| `sales_stage` Sales Stage | Data |  |  | FR-CRM-002 / FR-CRM-006 |
| `probability` Win Probability | Percent |  |  | FR-CRM-002 / FR-CRM-006 |
| `knit360_business_status` Business Status | Select | Open / In Negotiation / Proposal Sent / Won / Lost |  | FR-CRM-002 / FR-CRM-006 |
| `loss_reason` Loss Reason | Small Text |  |  | FR-CRM-002 / FR-CRM-006 |
| `items` Items | Table | KNIT 360 Opportunity Item |  | FR-CRM-002 / FR-CRM-006 |

### KNIT 360 Opportunity Item (child table)


| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `item_code` Item Code | Data |  |  | FR-CRM-002 |
| `description` Description | Small Text |  |  | FR-CRM-002 |
| `qty` Quantity | Float |  |  | FR-CRM-002 |

### KNIT 360 Task (record)

Naming: `TASK-.YYYY.-.####`
Roles: Sales Manager, Sales User, System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `lead` Lead | Link | KNIT 360 Lead | yes | FR-CRM-005 |
| `organization_name` Organization | Data |  |  | FR-CRM-005 |
| `task_type` Type | Select | Call / Meeting / Email / Other | yes | FR-CRM-005 |
| `due_date` Date | Date |  | yes | FR-CRM-005 |
| `due_time` Time | Time |  | yes | FR-CRM-005 |
| `done` Done | Check |  |  | FR-CRM-005 |
| `description` Description | Small Text |  | yes | FR-CRM-005 |
| `reminder_sent` Reminder Sent | Check |  |  | FR-CRM-005 |

### KNIT 360 Territory (record)

Naming: `field:territory_name`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `territory_name` Territory Name | Data |  | yes | FR-CRM-003 |
| `parent_territory` Parent | Link | KNIT 360 Territory |  | FR-CRM-003 |
| `is_group` Is Group | Check |  |  | FR-CRM-003 |
| `lft` lft | Int |  |  | FR-CRM-003 |
| `rgt` rgt | Int |  |  | FR-CRM-003 |
| `old_parent` Old Parent | Data |  |  | FR-CRM-003 |

## Finance

### KNIT 360 Account (record)

Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `account_name` Account Name | Data |  | yes | FR-FIN-001 |
| `account_number` Account Number | Data |  |  | FR-FIN-001 |
| `company` Company | Link | KNIT 360 Company | yes | FR-PADM-1.1.1 |
| `root_type` Root Type | Select | Asset / Liability / Income / Expense / Equity |  | FR-FIN-001 |
| `account_type` Account Type | Select |  / Accumulated Depreciation / Bank / Cash / Cost of Goods Sold / Depreciation /  |  | FR-FIN-001 |
| `account_currency` Account Currency | Link | Currency |  | FR-PADM-1.4.6 |
| `parent_account` Parent | Link | KNIT 360 Account |  | FR-FIN-001 |
| `is_group` Is Group | Check |  |  | FR-FIN-001 |
| `lft` lft | Int |  |  | FR-FIN-001 |
| `rgt` rgt | Int |  |  | FR-FIN-001 |
| `old_parent` Old Parent | Data |  |  | FR-FIN-001 |
| `balance_must_be` Balance Must Be | Select |  / Debit / Credit |  | FR-FIN-001 |
| `disabled` Disabled | Check |  |  | FR-FIN-001 |

### KNIT 360 Cost Center (record)

Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `cost_center_name` Cost Center Name | Data |  | yes | FR-FIN-006 |
| `cost_center_number` Cost Center Number | Data |  |  | FR-FIN-006 |
| `company` Company | Link | KNIT 360 Company | yes | FR-PADM-1.1.1 |
| `parent_cost_center` Parent | Link | KNIT 360 Cost Center |  | FR-FIN-001 |
| `is_group` Is Group | Check |  |  | FR-FIN-001 |
| `lft` lft | Int |  |  | FR-FIN-001 |
| `rgt` rgt | Int |  |  | FR-FIN-001 |
| `old_parent` Old Parent | Data |  |  | FR-FIN-001 |
| `disabled` Disabled | Check |  |  | FR-FIN-006 |

### KNIT 360 Credit Note (record)

Naming: `CRN-.YYYY.-.####`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `customer` Customer | Link | KNIT 360 Customer | yes | FR-SALES-006 / FR-SALES-007 / FR-FIN-003 |
| `company` Company | Link | KNIT 360 Company | yes | FR-SALES-006 / FR-SALES-007 / FR-FIN-003 |
| `sales_invoice` Against Sales Invoice | Link | KNIT 360 Sales Invoice |  | FR-SALES-006 / FR-SALES-007 / FR-FIN-003 |
| `posting_date` Posting Date | Date |  | yes | FR-SALES-006 / FR-SALES-007 / FR-FIN-003 |
| `reason` Reason | Small Text |  | yes | FR-SALES-006 / FR-SALES-007 / FR-FIN-003 |
| `credit_to` Credit To | Link | KNIT 360 Account |  | FR-SALES-006 / FR-SALES-007 / FR-FIN-003 |
| `knit360_business_status` Business Status | Select | Draft / Pending Approval / Issued / Cancelled |  | FR-SALES-006 / FR-SALES-007 / FR-FIN-003 |
| `items` Items | Table | KNIT 360 Credit Note Item |  | FR-SALES-006 / FR-SALES-007 / FR-FIN-003 |
| `net_total` Net Total | Currency |  |  | FR-SALES-006 / FR-SALES-007 / FR-FIN-003 |
| `tax_template` Tax Template | Link | KNIT 360 Tax Template |  | FR-SALES-006 / FR-SALES-007 / FR-FIN-003 |
| `total_taxes` Total Taxes | Currency |  |  | FR-SALES-006 / FR-SALES-007 / FR-FIN-003 |
| `grand_total` Grand Total | Currency |  |  | FR-SALES-006 / FR-SALES-007 / FR-FIN-003 |

### KNIT 360 Credit Note Item (child table)

Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `item_code` Item Code | Data |  |  | FR-SALES-006 / FR-SALES-007 |
| `description` Description | Small Text |  |  | FR-SALES-006 / FR-SALES-007 |
| `qty` Quantity | Float |  |  | FR-SALES-006 / FR-SALES-007 |
| `uom` UOM | Link | KNIT 360 UOM |  | FR-SALES-006 / FR-SALES-007 |
| `rate` Rate | Currency |  |  | FR-SALES-006 / FR-SALES-007 |
| `amount` Amount | Currency |  |  | FR-SALES-006 / FR-SALES-007 |

### KNIT 360 Debit Note (record)

Naming: `DBN-.YYYY.-.####`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `supplier` Supplier | Link | KNIT 360 Supplier | yes | FR-PROC-006 / FR-FIN-002 |
| `company` Company | Link | KNIT 360 Company | yes | FR-PROC-006 / FR-FIN-002 |
| `supplier_invoice` Against Supplier Invoice | Link | KNIT 360 Supplier Invoice |  | FR-PROC-006 / FR-FIN-002 |
| `posting_date` Posting Date | Date |  | yes | FR-PROC-006 / FR-FIN-002 |
| `reason` Reason | Small Text |  | yes | FR-PROC-006 / FR-FIN-002 |
| `debit_to` Debit To | Link | KNIT 360 Account |  | FR-PROC-006 / FR-FIN-002 |
| `knit360_business_status` Business Status | Select | Draft / Pending Approval / Issued / Cancelled |  | FR-PROC-006 / FR-FIN-002 |
| `items` Items | Table | KNIT 360 Debit Note Item |  | FR-PROC-006 / FR-FIN-002 |
| `net_total` Net Total | Currency |  |  | FR-PROC-006 / FR-FIN-002 |
| `statutory_tax_amount` Statutory Tax Amount | Currency |  |  | FR-PROC-006 / FR-FIN-002 |
| `grand_total` Grand Total | Currency |  |  | FR-PROC-006 / FR-FIN-002 |

### KNIT 360 Debit Note Item (child table)

Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `item_code` Item Code | Data |  |  | FR-PROC-006 |
| `description` Description | Small Text |  |  | FR-PROC-006 |
| `qty` Quantity | Float |  |  | FR-PROC-006 |
| `uom` UOM | Link | KNIT 360 UOM |  | FR-PROC-006 |
| `rate` Rate | Currency |  |  | FR-PROC-006 |
| `amount` Amount | Currency |  |  | FR-PROC-006 |

### KNIT 360 Fiscal Year (record)

Naming: `field:year_name`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `year_name` Year Name | Data |  | yes | FR-FIN-007 |
| `year_start_date` Year Start Date | Date |  | yes | FR-FIN-007 |
| `year_end_date` Year End Date | Date |  | yes | FR-FIN-007 |
| `is_closed` Is Closed | Check |  |  | FR-FIN-007 |

### KNIT 360 GL Entry (record)

Naming: `GL-.YYYY.-.######`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `posting_date` Posting Date | Date |  | yes | FR-FIN-001 |
| `account` Account | Link | KNIT 360 Account | yes | FR-FIN-001 |
| `debit` Debit | Currency |  |  | FR-FIN-001 |
| `credit` Credit | Currency |  |  | FR-FIN-001 |
| `company` Company | Link | KNIT 360 Company | yes | FR-PADM-1.1.1 |
| `cost_center` Cost Center | Link | KNIT 360 Cost Center |  | FR-FIN-006 |
| `fiscal_year` Fiscal Year | Link | KNIT 360 Fiscal Year |  | FR-FIN-007 |
| `party_type` Party Type | Data |  |  | FR-FIN-002 / FR-FIN-003 |
| `party` Party | Data |  |  | FR-FIN-002 / FR-FIN-003 |
| `voucher_type` Voucher Type | Data |  | yes | FR-FIN-001 |
| `voucher_no` Voucher No | Data |  | yes | FR-FIN-001 |
| `against_voucher_type` Against Voucher Type | Data |  |  | FR-FIN-003 |
| `against_voucher` Against Voucher | Data |  |  | FR-FIN-003 |
| `against_account` Against Account | Small Text |  |  | FR-FIN-001 |
| `remarks` Remarks | Small Text |  |  | FR-FIN-001 |
| `is_cancelled` Is Cancelled | Check |  |  | FR-FIN-001 |

### KNIT 360 Journal Entry (record)

Naming: `JV-.YYYY.-.####`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `posting_date` Posting Date | Date |  | yes | FR-FIN-001 |
| `company` Company | Link | KNIT 360 Company | yes | FR-PADM-1.1.1 |
| `entry_type` Entry Type | Select | Journal Entry / Bank Entry / Cash Entry / Opening Entry / Depreciation Entry / W |  | FR-FIN-001 / FR-FIN-004 |
| `knit360_business_status` Business Status | Select | Draft / Pending Approval / Posted / Cancelled |  | FR-FIN-001 |
| `reference_number` Reference Number | Data |  |  | FR-FIN-004 |
| `reference_date` Reference Date | Date |  |  | FR-FIN-004 |
| `accounts` Accounts | Table | KNIT 360 Journal Entry Account | yes | FR-FIN-001 |
| `total_debit` Total Debit | Currency |  |  | FR-FIN-001 |
| `total_credit` Total Credit | Currency |  |  | FR-FIN-001 |
| `user_remark` User Remark | Small Text |  |  | FR-FIN-001 |

### KNIT 360 Journal Entry Account (child table)


| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `account` Account | Link | KNIT 360 Account | yes | FR-FIN-001 |
| `debit` Debit | Currency |  |  | FR-FIN-001 |
| `credit` Credit | Currency |  |  | FR-FIN-001 |
| `party_type` Party Type | Data |  |  | FR-FIN-002 / FR-FIN-003 |
| `party` Party | Data |  |  | FR-FIN-002 / FR-FIN-003 |
| `cost_center` Cost Center | Link | KNIT 360 Cost Center |  | FR-FIN-006 |
| `reference_type` Reference Type | Data |  |  | FR-FIN-003 |
| `reference_name` Reference Name | Data |  |  | FR-FIN-003 |

### KNIT 360 Mode of Payment (record)

Naming: `field:mode_name`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `mode_name` Mode Name | Data |  | yes | FR-FIN-004 |
| `payment_type` Payment Type | Select | Cash / Bank / General |  | FR-FIN-004 |
| `default_account` Default Account | Link | KNIT 360 Account |  | FR-FIN-004 |
| `disabled` Disabled | Check |  |  | FR-FIN-004 |

### KNIT 360 Payment Allocation (child table)


| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `reference_doctype` Against Document Type | Link | DocType | yes | FR-FIN-002 |
| `reference_name` Against Document | Dynamic Link | reference_doctype | yes | FR-FIN-002 |
| `outstanding_amount` Outstanding | Currency |  |  | FR-FIN-002 |
| `allocated_amount` Allocated Amount | Currency |  | yes | FR-FIN-002 |

### KNIT 360 Payment Entry (record)

Naming: `PAY-.YYYY.-.####`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `payment_direction` Direction | Select | Receive / Pay | yes | FR-FIN-002 / FR-FIN-004 |
| `party_type` Party Type | Select | KNIT 360 Customer / KNIT 360 Supplier | yes | FR-FIN-002 / FR-FIN-004 |
| `party` Party | Dynamic Link | party_type | yes | FR-FIN-002 / FR-FIN-004 |
| `company` Company | Link | KNIT 360 Company | yes | FR-FIN-002 / FR-FIN-004 |
| `payment_date` Payment Date | Date |  | yes | FR-FIN-002 / FR-FIN-004 |
| `amount` Amount | Currency |  | yes | FR-FIN-002 / FR-FIN-004 |
| `payment_mode` Payment Mode | Link | KNIT 360 Mode of Payment |  | FR-FIN-002 / FR-FIN-004 |
| `bank_account` Bank Account | Link | KNIT 360 Account | yes | FR-FIN-002 / FR-FIN-004 |
| `knit360_business_status` Business Status | Select | Draft / Pending Bank Authorization / Disbursed / Cleared / Rejected / Bounced /  |  | FR-FIN-002 / FR-FIN-004 |
| `allocations` Allocations | Table | KNIT 360 Payment Allocation |  | FR-FIN-002 / FR-FIN-004 |
| `allocated_total` Allocated | Currency |  |  | FR-FIN-002 / FR-FIN-004 |
| `unallocated_amount` Unallocated (held for the party) | Currency |  |  | FR-FIN-002 / FR-FIN-004 |
| `early_payment_discount` Early Payment Discount | Currency |  |  | FR-FIN-002 / FR-FIN-004 |

### KNIT 360 Payment Term (record)

Naming: `field:term_name`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `term_name` Term Name | Data |  | yes | FR-FIN-003 |
| `credit_days` Credit Days | Int |  |  | FR-FIN-003 |
| `invoice_portion` Invoice Portion | Percent |  |  | FR-FIN-003 |
| `description` Description | Small Text |  |  | FR-FIN-003 |

### KNIT 360 Payment Terms Template (record)

Naming: `field:template_name`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `template_name` Template Name | Data |  | yes | FR-FIN-003 |
| `terms` Terms | Table | KNIT 360 Payment Terms Template Row | yes | FR-FIN-003 |

### KNIT 360 Payment Terms Template Row (child table)


| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `payment_term` Payment Term | Link | KNIT 360 Payment Term | yes | FR-FIN-003 |
| `credit_days` Credit Days | Int |  |  | FR-FIN-003 |
| `invoice_portion` Invoice Portion | Percent |  |  | FR-FIN-003 |

### KNIT 360 Sales Invoice (record)

Naming: `SINV-.YYYY.-.####`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `customer` Customer | Link | KNIT 360 Customer | yes | FR-FIN-003 |
| `company` Company | Link | KNIT 360 Company | yes | FR-PADM-1.1.1 |
| `posting_date` Posting Date | Date |  | yes | FR-FIN-001 |
| `due_date` Due Date | Date |  |  | FR-FIN-003 |
| `sales_order` Sales Order | Link | KNIT 360 Sales Order |  | FR-SALES-003 |
| `delivery_note` Delivery Note | Link | KNIT 360 Delivery Note |  | FR-SALES-005 |
| `field_work_order` Field Work Order | Link | KNIT 360 Field Work Order |  | FR-MFS-002 / FR-FIN-003 |
| `currency` Currency | Link | Currency |  | FR-PADM-1.4.6 |
| `knit360_business_status` Business Status | Select | Draft / Pending Approval / Posted / Unpaid / Partly Paid / Overdue / Paid / Canc |  | FR-FIN-003 |
| `price_list` Price List | Link | KNIT 360 Price List |  | FR-SALES-004 The price list this document reads rates from. Left blank, the party's own default is used, then the company default for this side of the business. |
| `items` Items | Table | KNIT 360 Sales Invoice Item | yes | FR-FIN-003 |
| `tax_template` Tax Template | Link | KNIT 360 Tax Template |  | FR-TAX-001 |
| `total_taxes` Total Taxes | Currency |  |  | FR-TAX-001 |
| `net_total` Net Total | Currency |  |  | FR-FIN-003 |
| `grand_total` Grand Total | Currency |  |  | FR-FIN-003 |
| `outstanding_amount` Outstanding Amount | Currency |  |  | FR-FIN-003 |
| `debit_to` Debit To | Link | KNIT 360 Account |  | FR-FIN-003 |
| `payment_terms` Payment Terms | Small Text |  |  | FR-FIN-003 |

### KNIT 360 Sales Invoice Item (child table)


| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `item_code` Item Code | Data |  |  | FR-FIN-003 |
| `description` Description | Small Text |  |  | FR-FIN-003 |
| `qty` Quantity | Float |  |  | FR-FIN-003 |
| `uom` UOM | Link | KNIT 360 UOM |  | FR-PADM-1.4.7 |
| `rate` Rate | Currency |  |  | FR-FIN-003 |
| `price_list_rate` Price List Rate | Currency |  |  | FR-SALES-004 What the Item Price master holds for this item on this document's price list and date. Read by knit360_core.pricing.price_list, never typed. Kept even where the rate charged differs, so the difference is visible. |
| `amount` Amount | Currency |  |  | FR-FIN-003 |
| `income_account` Income Account | Link | KNIT 360 Account |  | FR-FIN-001 / FR-FIN-003 |
| `cost_center` Cost Center | Link | KNIT 360 Cost Center |  | FR-FIN-006 |

### KNIT 360 Supplier Invoice (record)

Naming: `PINV-.YYYY.-.####`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `supplier` Supplier | Link | KNIT 360 Supplier | yes | FR-FIN-002 |
| `bill_no` Vendor Invoice Number | Data |  |  | FR-FIN-002 |
| `bill_date` Vendor Invoice Date | Date |  |  | FR-FIN-002 |
| `company` Company | Link | KNIT 360 Company | yes | FR-FIN-002 |
| `purchase_order` Purchase Order | Link | KNIT 360 Purchase Order |  | FR-FIN-002 |
| `goods_receipt` Goods Receipt | Link | KNIT 360 Goods Receipt |  | FR-FIN-002 |
| `currency` Currency | Link | Currency |  | FR-FIN-002 |
| `knit360_business_status` Business Status | Select | Draft / On Hold / Variance Pending / Matched & Approved / Partially Paid / Paid  |  | FR-FIN-002 |
| `items` Items | Table | KNIT 360 Supplier Invoice Item |  | FR-FIN-002 |
| `freight_and_ancillary` Freight / Ancillary Charges | Currency |  |  | FR-FIN-002 |
| `tax_template` Tax Template | Link | KNIT 360 Tax Template |  | FR-FIN-002 |
| `statutory_tax_amount` Statutory Tax Amount | Currency |  |  | FR-FIN-002 |
| `net_total` Net Total | Currency |  |  | FR-FIN-002 |
| `grand_total` Grand Total | Currency |  |  | FR-FIN-002 |
| `credit_to` Credit To | Link | KNIT 360 Account |  | FR-FIN-002 The payable account this bill credits. Resolved from the company's Default Payable Account when the bill is saved, so a payment can land exactly where the bill put the debt. |
| `outstanding_amount` Outstanding Amount | Currency |  |  | FR-FIN-004 What is still owed on this bill. A cache of the ledger figure derived by knit360_core.finance.settlement, refreshed whenever a payment settles against it. |
| `payment_terms` Payment Terms | Small Text |  |  | FR-FIN-002 |

### KNIT 360 Supplier Invoice Item (child table)


| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `item_code` Item Code | Data |  |  | FR-FIN-002 |
| `qty` Billed Qty | Float |  |  | FR-FIN-002 |
| `rate` Unit Rate | Currency |  |  | FR-FIN-002 |
| `amount` Amount | Currency |  |  | FR-FIN-002 |

## HR

### KNIT 360 Holiday (child table)


| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `holiday_date` Date | Date |  | yes | FR-HR-003 |
| `description` Description | Data |  |  | FR-HR-003 |
| `is_weekly_off` Weekly Off | Check |  |  | FR-HR-003 |

### KNIT 360 Holiday List (record)

Naming: `field:holiday_list_name`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `holiday_list_name` Holiday List Name | Data |  | yes | FR-HR-003 |
| `company` Company | Link | KNIT 360 Company | yes | FR-HR-003 |
| `from_date` From Date | Date |  | yes | FR-HR-003 |
| `to_date` To Date | Date |  | yes | FR-HR-003 |
| `total_holidays` Total Holidays | Int |  |  | FR-HR-003 |
| `holidays` Holidays | Table | KNIT 360 Holiday |  | FR-HR-003 |

### KNIT 360 Leave Allocation (record)

Naming: `LAL-.YYYY.-.####`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `employee` Employee | Link | KNIT 360 Employee | yes | FR-HR-001 |
| `leave_type` Leave Type | Link | KNIT 360 Leave Type | yes | FR-HR-003 |
| `company` Company | Link | KNIT 360 Company | yes | FR-HR-003 |
| `leave_period` Leave Period | Link | KNIT 360 Leave Period | yes | FR-HR-003 |
| `from_date` From Date | Date |  | yes | FR-HR-003 |
| `to_date` To Date | Date |  | yes | FR-HR-003 |
| `knit360_business_status` Business Status | Select | Draft / Allocated / Cancelled |  | FR-HR-003 |
| `new_leaves_allocated` New Leaves Allocated | Float |  | yes | FR-HR-003 |
| `carried_forward` Carried Forward | Float |  |  | FR-HR-003 |
| `total_leaves_allocated` Total Leaves Allocated | Float |  |  | FR-HR-003 |
| `description` Description | Small Text |  |  | FR-HR-003 |

### KNIT 360 Leave Application (record)

Naming: `LAP-.YYYY.-.####`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `employee` Employee | Link | KNIT 360 Employee | yes | FR-HR-001 |
| `leave_type` Leave Type | Link | KNIT 360 Leave Type | yes | FR-HR-003 |
| `company` Company | Link | KNIT 360 Company | yes | FR-HR-003 |
| `from_date` From Date | Date |  | yes | FR-HR-003 |
| `to_date` To Date | Date |  | yes | FR-HR-003 |
| `half_day` Half Day | Check |  |  | FR-HR-003 |
| `knit360_business_status` Business Status | Select | Draft / Pending Approval / Approved / Rejected / Cancelled |  | FR-HR-003 |
| `holiday_list` Holiday List | Link | KNIT 360 Holiday List |  | FR-HR-003 |
| `total_leave_days` Total Leave Days | Float |  |  | FR-HR-003 |
| `leave_balance` Balance Before This Application | Float |  |  | FR-HR-003 |
| `posting_date` Posting Date | Date |  |  | FR-HR-003 |
| `leave_approver` Leave Approver | Link | User |  | FR-HR-003 |
| `reason` Reason | Small Text |  |  | FR-HR-003 |

### KNIT 360 Leave Ledger Entry (record)

Naming: `LLE-.YYYY.-.######`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `employee` Employee | Link | KNIT 360 Employee | yes | FR-HR-001 |
| `leave_type` Leave Type | Link | KNIT 360 Leave Type | yes | FR-HR-003 |
| `company` Company | Link | KNIT 360 Company | yes | FR-HR-003 |
| `posting_date` Posting Date | Date |  | yes | FR-HR-003 |
| `leaves` Leaves | Float |  | yes | FR-HR-003 |
| `leave_period` Leave Period | Link | KNIT 360 Leave Period |  | FR-HR-003 |
| `from_date` From Date | Date |  |  | FR-HR-003 |
| `to_date` To Date | Date |  |  | FR-HR-003 |
| `voucher_type` Voucher Type | Data |  | yes | FR-HR-003 |
| `voucher_no` Voucher No | Data |  | yes | FR-HR-003 |
| `is_cancelled` Cancelled | Check |  |  | FR-HR-003 |
| `remarks` Remarks | Small Text |  |  | FR-HR-003 |

### KNIT 360 Leave Period (record)

Naming: `field:period_name`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `period_name` Leave Period | Data |  | yes | FR-HR-003 |
| `company` Company | Link | KNIT 360 Company | yes | FR-HR-003 |
| `from_date` From Date | Date |  | yes | FR-HR-003 |
| `to_date` To Date | Date |  | yes | FR-HR-003 |
| `is_active` Active | Check |  |  | FR-HR-003 |
| `holiday_list` Default Holiday List | Link | KNIT 360 Holiday List |  | FR-HR-003 |

### KNIT 360 Leave Type (record)

Naming: `field:leave_type_name`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `leave_type_name` Leave Type | Data |  | yes | FR-HR-003 |
| `description` Description | Small Text |  |  | FR-HR-003 |
| `is_paid_leave` Paid Leave | Check |  |  | FR-HR-003 |
| `is_carry_forward` Carry Forward | Check |  |  | FR-HR-003 |
| `allow_negative_balance` Allow Negative Balance | Check |  |  | FR-HR-003 |
| `include_holidays_in_leave` Count Holidays As Leave | Check |  |  | FR-HR-003 |
| `max_leaves_allowed` Maximum Leaves Per Period | Float |  |  | FR-HR-003 |

## Inventory

### KNIT 360 Brand (record)

Naming: `field:brand_name`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `brand_name` Brand | Data |  | yes | FR-INV-001 |
| `description` Description | Small Text |  |  | FR-INV-001 |

### KNIT 360 Item (record)

Naming: `field:item_code`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `item_code` Item Code | Data |  | yes | FR-INV-001 / FR-PADM-1.4.3 |
| `item_name` Item Name | Data |  |  | FR-INV-001 / FR-PADM-1.4.3 |
| `item_group` Category | Link | KNIT 360 Item Group |  | FR-INV-001 / FR-PADM-1.4.3 |
| `stock_uom` Stock UOM | Link | KNIT 360 UOM |  | FR-INV-001 / FR-PADM-1.4.3 |
| `hsn_sac_code` HSN / SAC Code | Data |  |  | FR-INV-001 / FR-PADM-1.4.3 |
| `is_batch_tracked` Batch Tracked | Check |  |  | FR-INV-001 / FR-PADM-1.4.3 |
| `is_serial_tracked` Serial Tracked | Check |  |  | FR-INV-001 / FR-PADM-1.4.3 |
| `warranty_period_months` Standard Warranty (Months) | Int |  |  | FR-MFS-006 / FR-AST-003 |
| `is_main_product` Main Product | Check |  |  | FR-INV-001 |
| `raw_material_count` Raw Materials Used | Int |  |  | FR-INV-001 |
| `total_units` Total Units Used | Float |  |  | FR-INV-001 |
| `raw_materials` Raw Materials | Table | KNIT 360 Item Raw Material |  | FR-INV-001 |
| `where_used_html` Where Used | HTML |  |  |  |
| `safety_stock` Safety Stock | Float |  |  | FR-INV-001 / FR-PADM-1.4.3 |
| `valuation_method` Valuation Method | Select |  / FIFO / Moving Average |  | FR-INV-006 |
| `brand` Brand | Link | KNIT 360 Brand |  | FR-INV-001 |
| `item_description` Description | Small Text |  |  | FR-INV-001 |
| `is_sales_item` Is Sales Item | Check |  |  | FR-INV-001 |
| `is_purchase_item` Is Purchase Item | Check |  |  | FR-INV-001 |
| `disabled` Disabled | Check |  |  | FR-INV-001 |

### KNIT 360 Item Group (record)

Naming: `field:item_group_name`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `item_group_name` Item Group Name | Data |  | yes | FR-INV-001 |
| `parent_item_group` Parent | Link | KNIT 360 Item Group |  | FR-INV-001 |
| `is_group` Is Group | Check |  |  | FR-INV-001 |
| `lft` lft | Int |  |  | FR-INV-001 |
| `rgt` rgt | Int |  |  | FR-INV-001 |
| `old_parent` Old Parent | Data |  |  | FR-INV-001 |
| `description` Description | Small Text |  |  | FR-INV-001 |

### KNIT 360 Item Price (record)

Naming: `PRC-.######`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `item_code` Item | Link | KNIT 360 Item | yes | FR-SALES-004 |
| `price_list` Price List | Link | KNIT 360 Price List | yes | FR-SALES-004 |
| `uom` UOM | Link | KNIT 360 UOM |  | FR-PADM-1.4.7 |
| `rate` Rate | Currency | currency | yes | FR-SALES-004 |
| `currency` Currency | Link | Currency |  | FR-PADM-1.4.6 |
| `is_main_product` Main Product | Check |  |  | FR-SALES-004 |
| `cost_price_list` Raw Material Prices From | Link | KNIT 360 Price List |  | FR-SALES-004 |
| `material_cost` Material Cost | Currency | currency |  | FR-SALES-004 / FR-INV-006 |
| `margin_type` Margin Type | Select | Percentage / Amount |  | FR-SALES-004 |
| `margin` Margin | Float |  |  | FR-SALES-004 |
| `unpriced_materials` Raw Materials Without a Price | Small Text |  |  | FR-SALES-004 |
| `valid_from` Valid From | Date |  |  | FR-SALES-004 |
| `valid_upto` Valid Upto | Date |  |  | FR-SALES-004 |

### KNIT 360 Item Raw Material (child table)


| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `item_code` Raw Material | Link | KNIT 360 Item | yes | FR-INV-001 |
| `item_name` Name | Data |  |  | FR-INV-001 |
| `qty` Count | Float |  | yes | FR-INV-001 |
| `stock_uom` Unit | Link | KNIT 360 UOM |  | FR-INV-001 / FR-PADM-1.4.7 |

### KNIT 360 Price List (record)

Naming: `field:price_list_name`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `price_list_name` Price List Name | Data |  | yes | FR-SALES-004 |
| `currency` Currency | Link | Currency | yes | FR-PADM-1.4.6 |
| `applies_to` Applies To | Select | Selling / Buying | yes | FR-SALES-004 |
| `is_default` Is Default | Check |  |  | FR-SALES-004 |
| `disabled` Disabled | Check |  |  | FR-SALES-004 |

### KNIT 360 Product Build (record)

Naming: `PB-.YYYY.-.####`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `product` Main Product | Link | KNIT 360 Item | yes | FR-INV-002 |
| `qty` Quantity to Build | Float |  | yes | FR-INV-002 |
| `company` Company | Link | KNIT 360 Company | yes | FR-PADM-1.1.1 |
| `knit360_business_status` Business Status | Select | Draft / Built / Cancelled |  | FR-INV-002 |
| `posting_date` Build Date | Date |  |  | FR-INV-002 |
| `source_warehouse` Raw Materials From | Link | KNIT 360 Warehouse | yes | FR-INV-002 |
| `target_warehouse` Finished Product To | Link | KNIT 360 Warehouse | yes | FR-INV-002 |
| `materials` Raw Materials | Table | KNIT 360 Product Build Item |  | FR-INV-002 |
| `total_material_cost` Material Cost | Currency |  |  | FR-INV-006 |
| `unit_cost` Cost per Product Built | Currency |  |  | FR-INV-006 |

### KNIT 360 Product Build Item (child table)


| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `item_code` Raw Material | Link | KNIT 360 Item | yes | FR-INV-002 |
| `per_unit_qty` Count per Product | Float |  |  | FR-INV-002 |
| `required_qty` Needed | Float |  |  | FR-INV-002 |
| `available_qty` In Stock | Float |  |  | FR-INV-002 |
| `valuation_rate` Cost | Currency |  |  | FR-INV-006 |
| `cost_amount` Cost Total | Currency |  |  | FR-INV-006 |

### KNIT 360 Stock Reservation (record)

Naming: `RSV-.YYYY.-.####`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `sales_order` Sales Order | Link | KNIT 360 Sales Order | yes | FR-INV-002 |
| `item_code` Item Code | Data |  |  | FR-INV-002 |
| `company` Company | Link | KNIT 360 Company | yes | FR-INV-002 |
| `warehouse` Warehouse | Link | KNIT 360 Warehouse |  | FR-INV-002 |
| `reserved_qty` Reserved Quantity | Float |  |  | FR-INV-002 |
| `batch_no` Batch Number | Data |  |  | FR-INV-002 |
| `serial_numbers` Serial Numbers | Small Text |  |  | FR-INV-002 |

## MRP

### KNIT 360 Material Plan (record)

Naming: `MRP-.YYYY.-.####`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `title` Plan Title | Data |  | yes | FR-MRP-002 / FR-MRP-004 |
| `sales_order` Against Sales Order | Link | KNIT 360 Sales Order |  | FR-MRP-002 / FR-MRP-004 |
| `company` Company | Link | KNIT 360 Company | yes | FR-MRP-002 / FR-MRP-004 |
| `bom` BOM | Link | KNIT 360 BOM |  | FR-MRP-002 / FR-MRP-004 |
| `plan_date` Plan Date | Date |  |  | FR-MRP-002 / FR-MRP-004 |
| `items` Requirements | Table | KNIT 360 Material Plan Item |  | FR-MRP-002 / FR-MRP-004 |

### KNIT 360 Material Plan Item (child table)


| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `item_code` Item Code | Data |  |  | FR-MRP-002 |
| `required_qty` Required Qty | Float |  |  | FR-MRP-002 |
| `on_hand_qty` On Hand | Float |  |  | FR-MRP-002 |
| `shortage_qty` Shortage | Float |  |  | FR-MRP-002 |
| `required_by` Required By | Date |  |  | FR-MRP-002 |

## Maintenance

### KNIT 360 Field Work Order (record)

Naming: `FWO-.YYYY.-.####`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `work_type` Work Type | Select | Installation / Preventive Maintenance / Breakdown Repair | yes | FR-MFS-007 / FR-MFS-003 / FR-MFS-004 |
| `asset` Asset | Link | KNIT 360 Asset | yes | FR-MFS-002 / FR-MFS-007 |
| `customer` Customer | Link | KNIT 360 Customer |  | FR-MFS-002 / FR-CRM-003 |
| `service_request` Service Request | Link | KNIT 360 Service Request |  | FR-MFS-002 / FR-MFS-007 |
| `maintenance_schedule` Maintenance Schedule | Link | KNIT 360 Maintenance Schedule |  | FR-MFS-003 |
| `company` Company | Link | KNIT 360 Company | yes | FR-MFS-002 / FR-MFS-007 |
| `knit360_business_status` Business Status | Select | Scheduled / In Progress / Pending Parts / On Hold / Work Complete / Customer Sig |  | FR-MFS-002 / FR-MFS-007 |
| `posting_date` Work Date | Date |  |  | FR-MFS-005 / FR-INV-002 |
| `assigned_technician` Assigned Technician | Link | User |  | FR-MFS-002 / FR-MFS-007 |
| `planned_start` Planned Start | Datetime |  |  | FR-MFS-002 / FR-MFS-007 |
| `planned_end` Planned End | Datetime |  |  | FR-MFS-002 / FR-MFS-007 |
| `actual_labor_hours` Actual Labour Hours | Float |  |  | FR-MFS-002 / FR-MFS-007 |
| `travel_hours` Travel Hours | Float |  |  | FR-MFS-002 / FR-MFS-007 |
| `sop` Standard Operating Procedures | Text |  |  | FR-MFS-002 / FR-MFS-007 |
| `findings` Findings / Action Notes | Text |  |  | FR-MFS-002 / FR-MFS-007 |
| `customer_signature` Customer Signature | Data |  |  | FR-MFS-002 / FR-MFS-007 |
| `warranty_entitlement` Under Warranty | Check |  |  | FR-MFS-002 / FR-MFS-007 |
| `covering_contract` Covering Contract | Link | KNIT 360 Service Contract |  | FR-MFS-006 |
| `parts_warehouse` Spare Parts From | Link | KNIT 360 Warehouse |  | FR-MFS-005 / FR-INV-001 |
| `items` Parts and Charges | Table | KNIT 360 Field Work Order Item |  | FR-MFS-005 / FR-MFS-002 |
| `parts_cost` Parts Cost | Currency |  |  | FR-MFS-005 / FR-INV-006 |
| `sales_invoice` Service Invoice | Link | KNIT 360 Sales Invoice |  | FR-MFS-002 / FR-FIN-003 |

### KNIT 360 Field Work Order Item (child table)


| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `line_type` Type | Select | Spare Part / Labour / Travel | yes | FR-MFS-002 / FR-MFS-005 |
| `item_code` Item | Link | KNIT 360 Item | yes | FR-MFS-005 / FR-INV-001 |
| `description` Description | Small Text |  |  | FR-MFS-002 |
| `qty` Quantity | Float |  | yes | FR-MFS-005 |
| `coverage` Cover | Select | Billable to Customer / Warranty Covered / Contract Covered |  | FR-MFS-006 / FR-MFS-002 |
| `valuation_rate` Cost | Currency |  |  | FR-INV-006 / FR-MFS-005 |
| `stock_value` Cost Total | Currency |  |  | FR-INV-006 / FR-MFS-005 |

### KNIT 360 Maintenance Schedule (record)

Naming: `MS-.YYYY.-.####`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `asset` Asset | Link | KNIT 360 Asset | yes | FR-MFS-003 / FR-MFS-004 |
| `customer` Customer | Link | KNIT 360 Customer |  | FR-MFS-003 / FR-CRM-003 |
| `service_contract` Service Contract | Link | KNIT 360 Service Contract |  | FR-MFS-003 / FR-MFS-004 |
| `company` Company | Link | KNIT 360 Company | yes | FR-MFS-003 / FR-MFS-004 |
| `trigger_type` Trigger Type | Select | Calendar Days |  | FR-MFS-003 / FR-MFS-004 |
| `trigger_value` Interval (Days) | Float |  |  | FR-MFS-003 / FR-MFS-004 |
| `next_due_date` Next Visit Due | Date |  |  | FR-MFS-003 |
| `last_done_date` Last Visit | Date |  |  | FR-MFS-003 / FR-AST-006 |
| `tasks` Maintenance Tasks / Checklist | Text |  |  | FR-MFS-003 / FR-MFS-004 |

### KNIT 360 Service Contract (record)

Naming: `SC-.YYYY.-.####`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `asset` Asset | Link | KNIT 360 Asset | yes | FR-AST-003 / FR-MFS-006 |
| `customer` Customer | Link | KNIT 360 Customer |  | FR-MFS-006 / FR-CRM-003 |
| `contract_type` Contract Type | Select | Standard Warranty / Extended Warranty / AMC / CMC | yes | FR-AST-003 / FR-MFS-006 |
| `company` Company | Link | KNIT 360 Company | yes | FR-AST-003 / FR-MFS-006 |
| `start_date` Start Date | Date |  |  | FR-AST-003 / FR-MFS-006 |
| `end_date` End Date | Date |  |  | FR-AST-003 / FR-MFS-006 |
| `sla_tier` SLA Tier | Data |  |  | FR-AST-003 / FR-MFS-006 |
| `knit360_business_status` Business Status | Select | Draft / Active / In Coverage / Expiring Soon / Expired / Voided / Terminated |  | FR-AST-003 / FR-MFS-006 |
| `parts_covered` Parts Covered | Check |  |  | FR-AST-003 / FR-MFS-006 |
| `labor_covered` Labour Covered | Check |  |  | FR-AST-003 / FR-MFS-006 |
| `travel_covered` Travel Covered | Check |  |  | FR-AST-003 / FR-MFS-006 |
| `exclusions` Exclusions | Text |  |  | FR-AST-003 / FR-MFS-006 |

### KNIT 360 Service Dispatch (record)

Naming: `DSP-.YYYY.-.####`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `service_request` Service Request | Link | KNIT 360 Service Request | yes | FR-MFS-007 / FR-MFS-001 |
| `assigned_technician` Assigned Technician | Link | User |  | FR-MFS-007 / FR-MFS-001 |
| `company` Company | Link | KNIT 360 Company | yes | FR-MFS-007 / FR-MFS-001 |
| `scheduled_datetime` Scheduled Appointment | Datetime |  |  | FR-MFS-007 / FR-MFS-001 |
| `required_competencies` Required Competencies | Small Text |  |  | FR-MFS-007 / FR-MFS-001 |
| `knit360_business_status` Business Status | Select | Unassigned / Assigned / Dispatched / En Route / On Site / Work Started / Reassig |  | FR-MFS-007 / FR-MFS-001 |
| `site_latitude` Site Latitude | Float |  |  | FR-MFS-007 / FR-MFS-001 |
| `site_longitude` Site Longitude | Float |  |  | FR-MFS-007 / FR-MFS-001 |

### KNIT 360 Service Request (record)

Naming: `SR-.YYYY.-.####`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `asset` Installed Asset | Link | KNIT 360 Asset | yes | FR-MFS-004 / FR-MFS-007 |
| `customer` Customer | Link | KNIT 360 Customer |  | FR-MFS-004 / FR-MFS-007 |
| `request_timestamp` Request Timestamp | Datetime |  |  | FR-MFS-004 / FR-MFS-007 |
| `company` Company | Link | KNIT 360 Company | yes | FR-MFS-004 / FR-MFS-007 |
| `fault_symptom_code` Fault Symptom Code | Data |  |  | FR-MFS-004 / FR-MFS-007 |
| `priority` Urgency / Priority | Data |  |  | FR-MFS-004 / FR-MFS-007 |
| `knit360_business_status` Business Status | Select | Logged / Open / Triaged / Dispatched / Scheduled / Work In Progress / Resolved / |  | FR-MFS-004 / FR-MFS-007 |
| `contact_details` Contact Details | Data |  |  | FR-MFS-004 / FR-MFS-007 |
| `warranty_status` Warranty / Contract Cover | Data |  |  | FR-MFS-006 / FR-MFS-004 |
| `covering_contract` Covering Contract | Link | KNIT 360 Service Contract |  | FR-MFS-006 / FR-MFS-004 |
| `problem_description` Problem Description | Text |  | yes | FR-MFS-004 / FR-MFS-007 |
| `site_access_constraints` Site Access Constraints | Text |  |  | FR-MFS-004 / FR-MFS-007 |

## Manufacturing

### KNIT 360 BOM (record)

Naming: `BOM-.YYYY.-.####`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `item_code` Produced Item | Link | KNIT 360 Item | yes | FR-MFG-001 |
| `quantity` Quantity | Float |  |  | FR-MFG-001 |
| `company` Company | Link | KNIT 360 Company | yes | FR-MFG-001 |
| `version` Version | Data |  |  | FR-MFG-001 |
| `is_active` Is Active | Check |  |  | FR-MFG-001 |
| `items` Components | Table | KNIT 360 BOM Item |  | FR-MFG-001 |

### KNIT 360 BOM Item (child table)


| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `item_code` Item Code | Link | KNIT 360 Item | yes | FR-MFG-001 |
| `qty` Quantity | Float |  | yes | FR-MFG-001 |
| `uom` UOM | Data |  |  | FR-MFG-001 |

### KNIT 360 Work Order (record)

Naming: `WO-.YYYY.-.####`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `production_item` Target Item | Link | KNIT 360 Item | yes | FR-MFG-003 |
| `bom` BOM | Link | KNIT 360 BOM | yes | FR-MFG-003 |
| `qty_to_produce` Quantity to Produce | Float |  | yes | FR-MFG-003 |
| `company` Company | Link | KNIT 360 Company | yes | FR-MFG-003 |
| `knit360_business_status` Business Status | Select | Not Started / In Process / Stopped / Completed / Cancelled |  | FR-MFG-003 |
| `posting_date` Production Date | Date |  |  | FR-MFG-003 / FR-INV-002 |
| `source_warehouse` Raw Materials From | Link | KNIT 360 Warehouse |  | FR-MFG-003 / FR-INV-002 |
| `target_warehouse` Finished Goods To | Link | KNIT 360 Warehouse |  | FR-MFG-003 / FR-INV-002 |
| `routing_sequence` Routing Sequence | Small Text |  |  | FR-MFG-003 |
| `assigned_workstations` Assigned Workstations | Small Text |  |  | FR-MFG-003 |
| `sales_order` Against Sales Order | Link | KNIT 360 Sales Order |  | FR-MFG-003 |
| `materials` Materials | Table | KNIT 360 Work Order Item |  | FR-MFG-001 / FR-MFG-003 |
| `total_material_cost` Material Cost | Currency |  |  | FR-MFG-006 / FR-INV-006 |
| `produced_unit_cost` Cost per Unit Produced | Currency |  |  | FR-MFG-006 / FR-INV-006 |

### KNIT 360 Work Order Item (child table)


| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `item_code` Material | Link | KNIT 360 Item | yes | FR-MFG-001 / FR-MFG-003 |
| `required_qty` Quantity | Float |  |  | FR-MFG-001 / FR-MFG-003 |
| `valuation_rate` Cost | Currency |  |  | FR-INV-006 / FR-MFG-006 |
| `cost_amount` Cost Total | Currency |  |  | FR-INV-006 / FR-MFG-006 |

## Platform

### KNIT 360 Branch (record)

Naming: `field:branch_name`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `branch_name` Branch Name | Data |  | yes | FR-PADM-1.1.2 |
| `company` Company | Link | KNIT 360 Company | yes | FR-PADM-1.1.2 |
| `address` Address | Small Text |  |  | FR-PADM-1.1.2 |
| `contact` Contact | Data |  |  | FR-PADM-1.1.2 |
| `time_zone` Time Zone | Data |  |  | FR-PADM-1.1.2 |
| `operating_hours_start` Operating Hours Start | Time |  |  | FR-PADM-1.1.2 |
| `operating_hours_end` Operating Hours End | Time |  |  | FR-PADM-1.1.2 |

### KNIT 360 Business Unit (record)

Naming: `field:business_unit_name`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `business_unit_name` Business Unit Name | Data |  | yes | FR-PADM-1.1.3 |
| `company` Company | Link | KNIT 360 Company | yes | FR-PADM-1.1.3 |
| `product_line` Product Line | Data |  |  | FR-PADM-1.1.3 |
| `profit_center` Profit Center | Data |  |  | FR-PADM-1.1.3 |
| `cost_center` Cost Center | Data |  |  | FR-PADM-1.1.3 |

### KNIT 360 Company (record)

Naming: `field:company_name`
Roles: Sales Manager, Sales User, System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `company_name` Company Name | Data |  | yes | FR-PADM-1.1.1 |
| `business_type` Business Type | Data |  |  | FR-PADM-1.1.1 |
| `legal_entity` Legal Entity | Data |  |  | FR-PADM-1.1.1 |
| `default_currency` Default Currency | Link | Currency | yes | FR-PADM-1.1.1 |
| `tax_registration_number` Tax Registration Number | Data |  |  | FR-PADM-1.1.1 |
| `country` Country | Link | Country |  | FR-PADM-1.1.1 |
| `registered_address` Registered Address | Small Text |  |  | FR-PADM-1.1.1 |
| `contact_phone` Contact Phone | Data |  |  | FR-PADM-1.1.1 |
| `contact_email` Contact Email | Data |  |  | FR-PADM-1.1.1 |
| `company_logo` Logo | Attach Image |  |  | FR-PADM-1.1.1 |
| `bank_name` Bank Name | Data |  |  | FR-FIN-003 |
| `bank_account_number` Bank Account Number | Data |  |  | FR-FIN-003 |
| `bank_branch` Bank Branch | Data |  |  | FR-FIN-003 |
| `bank_ifsc` IFSC Code | Data |  |  | FR-FIN-003 |
| `quotation_intro_title` Introduction Heading | Data |  |  | FR-SALES-002 |
| `quotation_intro` Introduction | Text |  |  | FR-SALES-002 |
| `quotation_terms` Default Terms and Conditions | Text |  |  | FR-SALES-002 |
| `fiscal_year_start_date` Fiscal Year Start Date | Date |  |  | FR-PADM-1.1.1 |
| `fiscal_year_end_date` Fiscal Year End Date | Date |  |  | FR-PADM-1.1.1 |
| `abbreviation` Abbreviation | Data |  |  | FR-PADM-1.1.1 |
| `default_receivable_account` Default Receivable Account | Link | KNIT 360 Account |  | FR-FIN-003 |
| `default_payable_account` Default Payable Account | Link | KNIT 360 Account |  | FR-FIN-002 |
| `default_income_account` Default Income Account | Link | KNIT 360 Account |  | FR-FIN-003 |
| `default_expense_account` Default Expense Account | Link | KNIT 360 Account |  | FR-FIN-002 |
| `default_cash_account` Default Cash Account | Link | KNIT 360 Account |  | FR-FIN-004 |
| `default_bank_account` Default Bank Account | Link | KNIT 360 Account |  | FR-FIN-004 |
| `round_off_account` Round Off Account | Link | KNIT 360 Account |  | FR-FIN-001 |
| `write_off_tolerance` Write Off Tolerance | Currency |  |  | FR-FIN-003 |
| `default_stock_account` Default Stock Account | Link | KNIT 360 Account |  | FR-INV-006 |
| `default_freight_account` Default Freight Account | Link | KNIT 360 Account |  | FR-FIN-001 / FR-PROC-006 Where freight and ancillary charges on a supplier's bill are posted. A direct expense, not part of the cost of the stock -- see OQ-025 and DEC-033 for why, and for what that costs. |
| `default_cogs_account` Default Cost of Goods Sold Account | Link | KNIT 360 Account |  | FR-INV-006 |
| `stock_received_but_not_billed` Stock Received But Not Billed | Link | KNIT 360 Account |  | FR-INV-006 |
| `default_output_tax_account` Default Output Tax Account | Link | KNIT 360 Account |  | FR-TAX-001 |
| `default_input_tax_account` Default Input Tax Account | Link | KNIT 360 Account |  | FR-TAX-001 |
| `default_sales_returns_account` Default Sales Returns Account | Link | KNIT 360 Account |  | FR-FIN-001 / FR-SALES-007 Where a credit note puts what was given back. Kept apart from Sales so the books can say how much was returned. |
| `default_purchase_returns_account` Default Purchase Returns Account | Link | KNIT 360 Account |  | FR-FIN-001 / FR-PROC-006 Where a debit note puts what was sent back. |
| `default_service_income_account` Default Service Income Account | Link | KNIT 360 Account |  | FR-FIN-001 / FR-MFS-006 |
| `default_warranty_expense_account` Default Warranty Expense Account | Link | KNIT 360 Account |  | FR-FIN-001 / FR-MFS-005 / FR-MFS-006 |
| `default_cost_center` Default Cost Center | Link | KNIT 360 Cost Center |  | FR-FIN-006 |

### KNIT 360 Department (record)

Naming: `field:department_name`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `department_name` Department Name | Data |  | yes | FR-PADM-1.1.4 |
| `company` Company | Link | KNIT 360 Company | yes | FR-PADM-1.1.4 |
| `head` Head | Link | User |  | FR-PADM-1.1.4 |
| `cost_center` Cost Center | Data |  |  | FR-PADM-1.1.4 |
| `reporting_line` Reports To | Link | KNIT 360 Department |  | FR-PADM-1.1.4 |

### KNIT 360 Designation (record)

Naming: `field:designation_name`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `designation_name` Designation | Data |  | yes | FR-PADM-1.4.4 |
| `description` Description | Small Text |  |  | FR-PADM-1.4.4 |

### KNIT 360 Division (record)

Naming: `field:division_name`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `division_name` Division Name | Data |  | yes | FR-PADM-1.1.5 |
| `company` Company | Link | KNIT 360 Company | yes | FR-PADM-1.1.5 |
| `business_area` Business Area | Data |  |  | FR-PADM-1.1.5 |
| `strategy` Strategy | Small Text |  |  | FR-PADM-1.1.5 |
| `kpi` KPI | Small Text |  |  | FR-PADM-1.1.5 |

### KNIT 360 Employee (record)

Naming: `EMP-.####`
Roles: Sales Manager, Sales User, System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `employee_name` Employee Name | Data |  | yes | FR-PADM-1.4.4 |
| `employee_number` Employee Number | Data |  |  | FR-PADM-1.4.4 |
| `company` Company | Link | KNIT 360 Company | yes | FR-PADM-1.1.1 |
| `designation` Designation | Link | KNIT 360 Designation |  | FR-PADM-1.4.4 |
| `department` Department | Link | KNIT 360 Department |  | FR-PADM-1.1.4 |
| `reports_to` Reports To | Link | KNIT 360 Employee |  | FR-PADM-1.4.4 |
| `branch` Branch | Link | KNIT 360 Branch |  | FR-PADM-1.1.2 |
| `email` Work Email | Data | Email |  | FR-PADM-1.4.4 |
| `phone` Phone | Data | Phone |  | FR-PADM-1.4.4 |
| `user` Linked User | Link | User |  | FR-PADM-1.2.1 |
| `date_of_joining` Date of Joining | Date |  |  | FR-PADM-1.4.4 |
| `date_of_leaving` Date of Leaving | Date |  |  | FR-PADM-1.4.4 |
| `is_active` Is Active | Check |  |  | FR-PADM-1.4.4 |

### KNIT 360 Incoterm (record)

Naming: `field:code`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `code` Code | Data |  | yes | FR-SALES-005 |
| `title` Title | Data |  |  | FR-SALES-005 |
| `description` Description | Small Text |  |  | FR-SALES-005 |

### KNIT 360 Location (record)

Naming: `field:location_name`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `location_name` Location Name | Data |  | yes | FR-PADM-1.1.6 |
| `company` Company | Link | KNIT 360 Company | yes | FR-PADM-1.1.6 |
| `location_type` Location Type | Data |  |  | FR-PADM-1.1.6 |
| `latitude` Latitude | Float |  |  | FR-PADM-1.1.6 |
| `longitude` Longitude | Float |  |  | FR-PADM-1.1.6 |
| `geo_location` Geo Location | Geolocation |  |  | FR-PADM-1.1.6 |

### KNIT 360 Terms and Conditions (record)

Naming: `field:title`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `title` Title | Data |  | yes | FR-SALES-002 |
| `applies_to` Applies To | Select | Both / Selling / Buying |  | FR-SALES-002 |
| `terms` Terms | Text Editor |  |  | FR-SALES-002 |
| `disabled` Disabled | Check |  |  | FR-SALES-002 |

### KNIT 360 UOM (record)

Naming: `field:uom_name`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `uom_name` UOM Name | Data |  | yes | FR-PADM-1.4.7 |
| `symbol` Symbol | Data |  |  | FR-PADM-1.4.7 |
| `category` Category | Select |  / Quantity / Weight / Length / Area / Volume / Time / Temperature |  | FR-PADM-1.4.7 |
| `must_be_whole_number` Must Be Whole Number | Check |  |  | FR-PADM-1.4.7 |
| `disabled` Disabled | Check |  |  | FR-PADM-1.4.7 |

### KNIT 360 UOM Conversion (record)

Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `from_uom` From UOM | Link | KNIT 360 UOM | yes | FR-PADM-1.4.7 |
| `to_uom` To UOM | Link | KNIT 360 UOM | yes | FR-PADM-1.4.7 |
| `factor` Factor | Float |  | yes | FR-PADM-1.4.7 |

## Procurement

### KNIT 360 Goods Receipt (record)

Naming: `GRN-.YYYY.-.####`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `purchase_order` Purchase Order | Link | KNIT 360 Purchase Order |  | FR-PROC-005 / FR-WH-001 |
| `company` Company | Link | KNIT 360 Company | yes | FR-PROC-005 / FR-WH-001 |
| `challan_number` Delivery Challan / Packing Slip No | Data |  |  | FR-PROC-005 / FR-WH-001 |
| `challan_date` Challan Date | Date |  |  | FR-PROC-005 / FR-WH-001 |
| `knit360_business_status` Business Status | Select | Draft / Gate Logged / Received in Bay / Pending Inspection / Accepted & Staged / |  | FR-PROC-005 / FR-WH-001 |
| `carrier_name` Carrier Name | Data |  |  | FR-PROC-005 / FR-WH-001 |
| `vehicle_number` Vehicle Number | Data |  |  | FR-PROC-005 / FR-WH-001 |
| `receiving_warehouse` Receiving Warehouse / Bay | Link | KNIT 360 Warehouse | yes | FR-PROC-005 / FR-INV-002 |
| `items` Items | Table | KNIT 360 Goods Receipt Item |  | FR-PROC-005 / FR-WH-001 |

### KNIT 360 Goods Receipt Item (child table)


| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `item_code` Item Code | Link | KNIT 360 Item | yes | FR-PROC-005 / FR-INV-002 |
| `qty_arrived` Arrived Qty | Float |  | yes | FR-PROC-005 |
| `qty_rejected_on_arrival` Rejected on Arrival | Float |  |  | FR-PROC-005 |
| `rate` Rate | Currency |  | yes | FR-INV-006 |
| `accepted_qty` Accepted | Float |  |  | FR-PROC-005 / FR-INV-002 |
| `batch_no` Batch / Lot | Data |  |  | FR-PROC-005 |
| `expiry_date` Expiry Date | Date |  |  | FR-PROC-005 |

### KNIT 360 Purchase Order (record)

Naming: `PO-.YYYY.-.####`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `supplier` Supplier | Link | KNIT 360 Supplier | yes | FR-PROC-004 |
| `supplier_quotation` Supplier Quotation | Link | KNIT 360 Supplier Quotation |  | FR-PROC-004 |
| `company` Company | Link | KNIT 360 Company | yes | FR-PROC-004 |
| `order_date` Order Date | Date |  |  | FR-PROC-004 |
| `ship_to_warehouse` Ship To Warehouse | Link | KNIT 360 Warehouse |  | FR-PROC-004 |
| `knit360_business_status` Business Status | Select | Draft / Pending Approval / Approved / Ordered / Partially Received / On Hold / C |  | FR-PROC-004 |
| `price_list` Price List | Link | KNIT 360 Price List |  | FR-SALES-004 The price list this document reads rates from. Left blank, the party's own default is used, then the company default for this side of the business. |
| `items` Items | Table | KNIT 360 Purchase Order Item |  | FR-PROC-004 |
| `tax_template` Tax Template | Link | KNIT 360 Tax Template |  | FR-PROC-004 |
| `net_total` Net Total | Currency |  |  | FR-PROC-004 Sum of the line amounts, before tax. |
| `total_taxes` Total Taxes | Currency |  |  | FR-PROC-004 The tax template's rates applied to the net total. |
| `grand_total` Grand Total | Currency |  |  | FR-PROC-004 Net total plus tax. What the supplier is committed to. |
| `payment_terms` Payment Terms | Small Text |  |  | FR-PROC-004 |
| `incoterms` Incoterms | Data |  |  | FR-PROC-004 |

### KNIT 360 Purchase Order Item (child table)


| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `item_code` Item Code | Data |  |  | FR-PROC-004 |
| `description` Description | Small Text |  |  | FR-PROC-004 |
| `qty` Quantity | Float |  |  | FR-PROC-004 |
| `uom` UOM | Data |  |  | FR-PROC-004 |
| `rate` Agreed Rate | Currency |  |  | FR-PROC-004 |
| `price_list_rate` Price List Rate | Currency |  |  | FR-SALES-004 What the Item Price master holds for this item on this document's price list and date. Read by knit360_core.pricing.price_list, never typed. Kept even where the rate charged differs, so the difference is visible. |
| `discount_percentage` Discount % | Percent |  |  | FR-PROC-004 |
| `amount` Amount | Currency |  |  | FR-PROC-004 qty x rate less the line discount. Computed by knit360_core.pricing.totals. |
| `schedule_date` Delivery Date | Date |  |  | FR-PROC-004 |

### KNIT 360 Purchase Requisition (record)

Naming: `PR-.YYYY.-.####`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `title` Requisition Title | Data |  | yes | FR-PROC-001 |
| `company` Company | Link | KNIT 360 Company | yes | FR-PROC-001 |
| `required_by` Required By | Date |  |  | FR-PROC-001 |
| `items` Items | Table | KNIT 360 Purchase Requisition Item |  | FR-PROC-001 |

### KNIT 360 Purchase Requisition Item (child table)


| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `item_code` Item Code | Data |  |  | FR-PROC-001 |
| `description` Description | Small Text |  |  | FR-PROC-001 |
| `qty` Quantity | Float |  |  | FR-PROC-001 |
| `required_by` Required By | Date |  |  | FR-PROC-001 |

### KNIT 360 RFQ Item (child table)


| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `item_code` Item Code | Data |  |  | FR-PROC-002 |
| `description` Description | Small Text |  |  | FR-PROC-002 |
| `qty` Quantity | Float |  |  | FR-PROC-002 |

### KNIT 360 RFQ Supplier (child table)


| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `supplier` Supplier | Link | KNIT 360 Supplier |  | FR-PROC-002 |
| `responded` Responded | Check |  |  | FR-PROC-002 |

### KNIT 360 Request for Quotation (record)

Naming: `RFQ-.YYYY.-.####`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `title` Title | Data |  | yes | FR-PROC-002 |
| `requisition` Purchase Requisition | Link | KNIT 360 Purchase Requisition |  | FR-PROC-002 |
| `company` Company | Link | KNIT 360 Company | yes | FR-PROC-002 |
| `bid_closing_date` Bid Closing Date | Date |  |  | FR-PROC-002 |
| `delivery_deadline` Delivery Deadline | Date |  |  | FR-PROC-002 |
| `knit360_business_status` Business Status | Select | Draft / Published / Sent / Bidding Open / Bidding Closed / Evaluated / Cancelled |  | FR-PROC-002 |
| `suppliers` Suppliers | Table | KNIT 360 RFQ Supplier |  | FR-PROC-002 |
| `items` Items | Table | KNIT 360 RFQ Item |  | FR-PROC-002 |
| `technical_drawings_boq` Technical Drawings / BOQ | Text |  |  | FR-PROC-002 |
| `terms_and_conditions` Terms and Conditions | Text |  |  | FR-PROC-002 |

### KNIT 360 Supplier Quotation (record)

Naming: `SQ-.YYYY.-.####`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `supplier` Supplier | Link | KNIT 360 Supplier | yes | FR-PROC-003 |
| `rfq` Against RFQ | Link | KNIT 360 Request for Quotation |  | FR-PROC-003 |
| `company` Company | Link | KNIT 360 Company | yes | FR-PROC-003 |
| `currency` Currency | Link | Currency |  | FR-PROC-003 |
| `valid_till` Valid Till | Date |  |  | FR-PROC-003 |
| `technical_score` Technical Score | Float |  |  | FR-PROC-003 |
| `knit360_business_status` Business Status | Select | Draft / Received / Under Evaluation / Shortlisted / Awarded / Rejected / Expired |  | FR-PROC-003 |
| `items` Items | Table | KNIT 360 Supplier Quotation Item |  | FR-PROC-003 |
| `taxes` Taxes | Small Text |  |  | FR-PROC-003 |
| `net_total` Net Total | Currency |  |  | FR-PROC-003 Sum of the line amounts, before tax. |
| `grand_total` Grand Total | Currency |  |  | FR-PROC-003 Net total. Comparable across suppliers for the same RFQ. |
| `payment_terms` Payment Terms | Small Text |  |  | FR-PROC-003 |

### KNIT 360 Supplier Quotation Item (child table)


| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `item_code` Item Code | Data |  |  | FR-PROC-003 |
| `qty` Quantity | Float |  |  | FR-PROC-003 |
| `rate` Rate | Currency |  |  | FR-PROC-003 |
| `amount` Amount | Currency |  |  | FR-PROC-003 qty x rate. Computed by knit360_core.pricing.totals. |
| `lead_time_days` Lead Time (days) | Float |  |  | FR-PROC-003 |

## Quality

### KNIT 360 Inspection Parameter (child table)


| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `parameter` Parameter | Data |  |  | FR-QLTY-001 |
| `specification` Specification | Data |  |  | FR-QLTY-001 |

### KNIT 360 Inspection Reading (child table)


| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `parameter` Parameter | Data |  |  | FR-QLTY-002 |
| `specification` Specification | Data |  |  | FR-QLTY-002 |
| `reading` Reading | Data |  |  | FR-QLTY-002 |

### KNIT 360 Inspection Template (record)

Naming: `field:template_name`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `template_name` Template Name | Data |  | yes | FR-QLTY-001 |
| `item_code` Item Code | Data |  |  | FR-QLTY-001 |
| `parameters` Parameters | Table | KNIT 360 Inspection Parameter |  | FR-QLTY-001 |

### KNIT 360 Non Conformance Report (record)

Naming: `NCR-.YYYY.-.####`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `title` Title | Data |  | yes | FR-QLTY-006 |
| `quality_inspection` Source Inspection | Link | KNIT 360 Quality Inspection |  | FR-QLTY-006 |
| `company` Company | Link | KNIT 360 Company | yes | FR-QLTY-006 |
| `item_code` Item Code | Data |  |  | FR-QLTY-006 |
| `nonconformance_description` Non-Conformance Description | Text |  |  | FR-QLTY-006 |
| `corrective_action` Corrective Action | Text |  |  | FR-QLTY-006 |
| `preventive_action` Preventive Action | Text |  |  | FR-QLTY-006 |

### KNIT 360 Quality Inspection (record)

Naming: `QI-.YYYY.-.####`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `inspection_type` Inspection Type | Data |  |  | FR-QLTY-001 / FR-QLTY-002 / FR-QLTY-006 |
| `reference_name` Against Goods Receipt | Link | KNIT 360 Goods Receipt |  | FR-QLTY-001 / FR-QLTY-002 / FR-QLTY-006 |
| `purchase_order` Purchase Order | Link | KNIT 360 Purchase Order |  | FR-QLTY-001 / FR-QLTY-002 / FR-QLTY-006 |
| `company` Company | Link | KNIT 360 Company | yes | FR-QLTY-001 / FR-QLTY-002 / FR-QLTY-006 |
| `item_code` Item Code | Data |  |  | FR-QLTY-001 / FR-QLTY-002 / FR-QLTY-006 |
| `batch_no` Lot / Batch Number | Data |  |  | FR-QLTY-001 / FR-QLTY-002 / FR-QLTY-006 |
| `inspection_template` Inspection Template | Link | KNIT 360 Inspection Template |  | FR-QLTY-001 / FR-QLTY-002 / FR-QLTY-006 |
| `sample_size` Sample Size | Float |  |  | FR-QLTY-001 / FR-QLTY-002 / FR-QLTY-006 |
| `knit360_business_status` Business Status | Select | Pending Inspection / Under Testing / Quarantined / Accepted / Rejected / Accepte |  | FR-QLTY-001 / FR-QLTY-002 / FR-QLTY-006 |
| `readings` Readings | Table | KNIT 360 Inspection Reading |  | FR-QLTY-001 / FR-QLTY-002 / FR-QLTY-006 |

## Sales

### KNIT 360 Delivery Note (record)

Naming: `DN-.YYYY.-.####`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `sales_order` Sales Order | Link | KNIT 360 Sales Order |  | FR-SALES-005 |
| `company` Company | Link | KNIT 360 Company | yes | FR-SALES-005 |
| `source_warehouse` Ship From Warehouse | Link | KNIT 360 Warehouse | yes | FR-SALES-005 / FR-INV-002 |
| `delivery_note_date` Delivery Note Date | Date |  |  | FR-SALES-005 |
| `packing_slip_id` Packing Slip ID | Data |  |  | FR-SALES-005 |
| `tracking_number` Tracking Number | Data |  |  | FR-SALES-005 |
| `knit360_business_status` Business Status | Select | Draft / Dispatched / In Transit / Delivered / Return Initiated / Cancelled |  | FR-SALES-005 |
| `carrier_details` Carrier Details | Small Text |  |  | FR-SALES-005 |
| `vehicle_number` Vehicle Number | Data |  |  | FR-SALES-005 |
| `driver_details` Driver Details | Small Text |  |  | FR-SALES-005 |
| `ship_to_address` Ship To Address | Small Text |  |  | FR-SALES-005 |
| `items` Items | Table | KNIT 360 Delivery Note Item |  | FR-SALES-005 |

### KNIT 360 Delivery Note Item (child table)


| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `item_code` Item Code | Link | KNIT 360 Item | yes | FR-SALES-005 / FR-INV-002 |
| `description` Description | Small Text |  |  | FR-SALES-005 |
| `qty` Quantity | Float |  | yes | FR-SALES-005 |
| `serial_numbers` Serial Numbers | Small Text |  |  | FR-INV-003 / FR-AST-001 |
| `valuation_rate` Cost | Currency |  |  | FR-INV-006 |
| `stock_value` Cost Total | Currency |  |  | FR-INV-006 |

### KNIT 360 Enquiry (record)

Naming: `ENQ-.YYYY.-.####`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `title` Enquiry Title | Data |  | yes | FR-SALES-001 |
| `customer` Customer | Link | KNIT 360 Customer | yes | FR-SALES-001 |
| `opportunity` Opportunity | Link | KNIT 360 Opportunity |  | FR-SALES-001 |
| `company` Company | Link | KNIT 360 Company | yes | FR-SALES-001 |
| `receipt_date` Enquiry Receipt Date | Date |  |  | FR-SALES-001 |
| `response_deadline` Requested Response Deadline | Date |  |  | FR-SALES-001 |
| `knit360_business_status` Business Status | Select | Received / Under Review / Feasibility Confirmed / Quoted / Declined / Regret |  | FR-SALES-001 |
| `technical_specifications` Technical Specifications | Text |  |  | FR-SALES-001 |
| `delivery_location` Delivery Location | Small Text |  |  | FR-SALES-001 |
| `customer_target_price` Customer Target Price | Currency |  |  | FR-SALES-001 |
| `items` Items | Table | KNIT 360 Enquiry Item |  | FR-SALES-001 |

### KNIT 360 Enquiry Item (child table)


| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `item_code` Item Code | Data |  |  | FR-SALES-001 |
| `description` Description | Small Text |  |  | FR-SALES-001 |
| `qty` Quantity | Float |  |  | FR-SALES-001 |
| `uom` UOM | Link | KNIT 360 UOM |  | FR-SALES-001 |

### KNIT 360 Quotation (record)

Naming: `QTN-.YYYY.-.####`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `customer` Customer | Link | KNIT 360 Customer | yes | FR-SALES-002 / FR-SALES-004 |
| `enquiry` Enquiry | Link | KNIT 360 Enquiry |  | FR-SALES-002 / FR-SALES-004 |
| `opportunity` Opportunity | Link | KNIT 360 Opportunity |  | FR-SALES-002 / FR-SALES-004 |
| `company` Company | Link | KNIT 360 Company | yes | FR-SALES-002 / FR-SALES-004 |
| `currency` Currency | Link | Currency |  | FR-SALES-002 / FR-SALES-004 |
| `price_list` Price List | Link | KNIT 360 Price List |  | FR-SALES-002 / FR-SALES-004 |
| `valid_till` Valid Till | Date |  |  | FR-SALES-002 / FR-SALES-004 |
| `subject` Subject | Data |  |  | FR-SALES-002 / FR-SALES-004 |
| `knit360_business_status` Business Status | Select | Draft / Pending Approval / Issued / Sent / Accepted / Ordered / Expired / Declin |  | FR-SALES-002 / FR-SALES-004 |
| `items` Items | Table | KNIT 360 Quotation Item |  | FR-SALES-002 / FR-SALES-004 |
| `tax_template` Tax Template | Link | KNIT 360 Tax Template |  | FR-SALES-004 Rates applied to the net total (FR-SALES-004). A Link, so a template that does not exist is refused. |
| `net_total` Net Total | Currency |  |  | FR-SALES-004 Sum of the line amounts, before tax. |
| `total_taxes` Total Taxes | Currency |  |  | FR-SALES-004 The tax template's rates applied to the net total (FR-SALES-004). |
| `grand_total` Grand Total | Currency |  |  | FR-SALES-004 Net total plus tax. What the customer is quoted. |
| `payment_terms` Payment Terms | Small Text |  |  | FR-SALES-002 / FR-SALES-004 |
| `terms` Terms and Conditions | Text |  |  | FR-SALES-002 / FR-SALES-004 |

### KNIT 360 Quotation Item (child table)


| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `item_code` Item Code | Data |  |  | FR-SALES-002 / FR-SALES-004 |
| `description` Description | Small Text |  |  | FR-SALES-002 / FR-SALES-004 |
| `qty` Quantity | Float |  |  | FR-SALES-002 / FR-SALES-004 |
| `delivery` Delivery Date | Data |  |  | FR-SALES-002 / FR-SALES-004 |
| `uom` UOM | Link | KNIT 360 UOM |  | FR-SALES-002 / FR-SALES-004 |
| `unit_rate` Unit Rate | Currency |  |  | FR-SALES-002 / FR-SALES-004 |
| `price_list_rate` Price List Rate | Currency |  |  | FR-SALES-004 What the Item Price master holds for this item on this document's price list and date. Read by knit360_core.pricing.price_list, never typed. Kept even where the rate charged differs, so the difference is visible. |
| `discount_percentage` Discount % | Percent |  |  | FR-SALES-002 / FR-SALES-004 |
| `amount` Amount | Currency |  |  | FR-SALES-004 qty x unit rate less the line discount. Computed by knit360_core.pricing.totals, never typed. |

### KNIT 360 Sales Order (record)

Naming: `SO-.YYYY.-.####`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `customer` Customer | Link | KNIT 360 Customer | yes | FR-SALES-003 |
| `quotation` Quotation | Link | KNIT 360 Quotation |  | FR-SALES-003 |
| `company` Company | Link | KNIT 360 Company | yes | FR-SALES-003 |
| `customer_po_number` Customer PO Number | Data |  |  | FR-SALES-003 |
| `customer_po_date` Customer PO Date | Date |  |  | FR-SALES-003 |
| `currency` Currency | Link | Currency |  | FR-SALES-003 The currency the order is priced in. Matches the quotation it came from. |
| `knit360_business_status` Business Status | Select | Draft / Confirmed / Booked / In Fulfillment / On Hold / Delivered / Closed / Can |  | FR-SALES-003 |
| `price_list` Price List | Link | KNIT 360 Price List |  | FR-SALES-004 The price list this document reads rates from. Left blank, the party's own default is used, then the company default for this side of the business. |
| `items` Items | Table | KNIT 360 Sales Order Item |  | FR-SALES-003 |
| `billing_address` Billing Address | Small Text |  |  | FR-SALES-003 |
| `shipping_address` Shipping Address | Small Text |  |  | FR-SALES-003 |
| `tax_gstin_context` Tax GSTIN Context | Data |  |  | FR-SALES-003 |
| `payment_terms` Payment Terms | Small Text |  |  | FR-SALES-003 |
| `tax_template` Tax Template | Link | KNIT 360 Tax Template |  | FR-SALES-003 Rates applied to the net total (FR-SALES-004). |
| `net_total` Net Total | Currency |  |  | FR-SALES-003 Sum of the line amounts, before tax. |
| `total_taxes` Total Taxes | Currency |  |  | FR-SALES-003 The tax template's rates applied to the net total. |
| `grand_total` Grand Total | Currency |  |  | FR-SALES-003 Net total plus tax. The value of the order. |

### KNIT 360 Sales Order Item (child table)


| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `item_code` Item Code | Data |  |  | FR-SALES-003 |
| `description` Description | Small Text |  |  | FR-SALES-003 |
| `qty` Quantity | Float |  |  | FR-SALES-003 |
| `uom` UOM | Link | KNIT 360 UOM |  | FR-SALES-003 |
| `rate` Agreed Rate | Currency |  |  | FR-SALES-003 |
| `price_list_rate` Price List Rate | Currency |  |  | FR-SALES-004 What the Item Price master holds for this item on this document's price list and date. Read by knit360_core.pricing.price_list, never typed. Kept even where the rate charged differs, so the difference is visible. |
| `amount` Amount | Currency |  |  | FR-SALES-003 qty x rate. Computed by knit360_core.pricing.totals. |
| `delivery_date` Delivery Date | Date |  |  | FR-SALES-003 |

## Search

### KNIT 360 Search Index (record)

Naming: `hash`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `reference_doctype` Record Type | Link | DocType | yes |  |
| `reference_name` Document | Dynamic Link | reference_doctype | yes |  |
| `record_type` Shown As | Data |  |  |  |
| `route` Opens | Data |  |  |  |
| `weight` Rank | Int |  |  |  |
| `indexed_at` Indexed At | Datetime |  |  |  |
| `title` Title | Data |  |  |  |
| `subtitle` Subtitle | Data |  |  |  |
| `company` Company | Data |  |  |  |
| `content` Searchable Content | Text |  |  |  |

## Stock

### KNIT 360 Stock Ledger Entry (record)

Naming: `SLE-.YYYY.-.######`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `item_code` Item | Link | KNIT 360 Item | yes | FR-INV-002 |
| `warehouse` Warehouse | Link | KNIT 360 Warehouse | yes | FR-INV-002 |
| `company` Company | Link | KNIT 360 Company | yes | FR-INV-002 |
| `posting_date` Posting Date | Date |  | yes | FR-INV-002 |
| `voucher_type` Voucher Type | Data |  | yes | FR-INV-002 |
| `voucher_no` Voucher | Data |  | yes | FR-INV-002 |
| `actual_qty` Quantity | Float |  | yes | FR-INV-002 |
| `rate` Rate | Currency |  |  | FR-INV-006 |
| `value_change` Value Change | Currency |  |  | FR-INV-006 |
| `is_cancelled` Cancelled | Check |  |  | FR-INV-002 |
| `remarks` Remarks | Small Text |  |  | FR-INV-002 |

## Supplier Management

### KNIT 360 Sourcing Project (record)

Naming: `SRC-.YYYY.-.####`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `title` Sourcing Requirement | Data |  | yes | FR-SUPM-002 / FR-PROC-001 |
| `company` Company | Link | KNIT 360 Company | yes | FR-SUPM-002 / FR-PROC-001 |
| `commodity_categories` Target Item / Commodity Categories | Small Text |  |  | FR-SUPM-002 / FR-PROC-001 |
| `estimated_annual_spend` Estimated Annual Spend | Currency |  |  | FR-SUPM-002 / FR-PROC-001 |
| `knit360_business_status` Business Status | Select | Initiated / Supplier Discovery / Evaluation / Auditing / Qualified / Rejected /  |  | FR-SUPM-002 / FR-PROC-001 |
| `technical_capability_criteria` Technical Capability Criteria | Text |  |  | FR-SUPM-002 / FR-PROC-001 |
| `quality_certification_requirements` Quality Certification Requirements | Text |  |  | FR-SUPM-002 / FR-PROC-001 |
| `geographical_constraints` Geographical Constraints | Small Text |  |  | FR-SUPM-002 / FR-PROC-001 |

### KNIT 360 Supplier (record)

Naming: `field:supplier_name`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `supplier_name` Legal Vendor Name | Data |  | yes | FR-SUPM-001 / FR-SUPM-002 |
| `trade_name` Trade Name | Data |  |  | FR-SUPM-001 / FR-SUPM-002 |
| `supplier_classification` Classification Category | Data |  |  | FR-SUPM-001 / FR-SUPM-002 |
| `company` Company | Link | KNIT 360 Company | yes | FR-SUPM-001 / FR-SUPM-002 |
| `tax_registration_number` Tax Registration Number | Data |  |  | FR-SUPM-001 / FR-SUPM-002 |
| `default_currency` Default Currency | Link | Currency |  | FR-SUPM-001 / FR-SUPM-002 |
| `payment_terms` Standard Payment Terms | Small Text |  |  | FR-SUPM-001 / FR-SUPM-002 |
| `knit360_business_status` Business Status | Select | Prospect / Draft / Under Compliance Review / Approved / Active / Suspended / On  |  | FR-SUPM-001 / FR-SUPM-002 |
| `corporate_address` Corporate Address | Small Text |  |  | FR-SUPM-001 / FR-SUPM-002 |
| `contact_person` Contact Person | Data |  |  | FR-SUPM-001 / FR-SUPM-002 |
| `contact_phone` Phone | Data | Phone |  | FR-SUPM-001 / FR-SUPM-002 |
| `contact_email` Email | Data | Email |  | FR-SUPM-001 / FR-SUPM-002 |
| `bank_account_number` Bank Account Number | Data |  |  | FR-SUPM-001 / FR-SUPM-002 |
| `bank_ifsc` IFSC | Data |  |  | FR-SUPM-001 / FR-SUPM-002 |
| `bank_swift` SWIFT | Data |  |  | FR-SUPM-001 / FR-SUPM-002 |
| `bank_iban` IBAN | Data |  |  | FR-SUPM-001 / FR-SUPM-002 |
| `supplier_group` Supplier Group | Link | KNIT 360 Supplier Group |  | FR-SUPM-002 |

### KNIT 360 Supplier Group (record)

Naming: `field:supplier_group_name`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `supplier_group_name` Supplier Group | Data |  | yes | FR-SUPM-002 |
| `parent_supplier_group` Parent | Link | KNIT 360 Supplier Group |  | FR-SUPM-002 |
| `is_group` Is Group | Check |  |  | FR-SUPM-002 |
| `lft` lft | Int |  |  | FR-SUPM-002 |
| `rgt` rgt | Int |  |  | FR-SUPM-002 |
| `old_parent` Old Parent | Data |  |  | FR-SUPM-002 |

### KNIT 360 Supplier Scorecard (record)

Naming: `SCR-.YYYY.-.####`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `supplier` Supplier | Link | KNIT 360 Supplier | yes | FR-SUPM-003 / FR-SUPM-005 |
| `period_start` Period Start | Date |  |  | FR-SUPM-003 / FR-SUPM-005 |
| `period_end` Period End | Date |  |  | FR-SUPM-003 / FR-SUPM-005 |
| `knit360_business_status` Business Status | Select | Period Open / Calculating / Published / Rated / Archived |  | FR-SUPM-003 / FR-SUPM-005 |
| `on_time_delivery_rate` On-Time Delivery Rate | Percent |  |  | FR-SUPM-003 / FR-SUPM-005 |
| `acceptance_rate` Acceptance Rate | Percent |  |  | FR-SUPM-003 / FR-SUPM-005 |
| `quality_rejection_ppm` Quality Rejection PPM | Float |  |  | FR-SUPM-003 / FR-SUPM-005 |
| `price_variance` Invoice Price Variance | Percent |  |  | FR-SUPM-003 / FR-SUPM-005 |
| `response_turnaround_hours` Response Turnaround (hours) | Float |  |  | FR-SUPM-003 / FR-SUPM-005 |

## Tax

### KNIT 360 Tax Template (record)

Naming: `field:template_name`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `template_name` Template Name | Data |  | yes | FR-TAX-001 |
| `company` Company | Link | KNIT 360 Company | yes | FR-TAX-001 |
| `place_of_supply` Place of Supply | Data |  |  | FR-TAX-001 |
| `taxes` Taxes | Table | KNIT 360 Tax Template Row |  | FR-TAX-001 |

### KNIT 360 Tax Template Row (child table)


| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `tax_component` Component | Data |  |  | FR-TAX-001 |
| `rate` Rate | Percent |  |  | FR-TAX-001 |
| `tax_account` Posts To | Link | KNIT 360 Account |  | FR-TAX-001 |

## Warehouse

### KNIT 360 Bin (record)

Naming: `field:bin_code`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `bin_code` Bin Code | Data |  | yes | FR-WH-002 |
| `warehouse` Warehouse | Link | KNIT 360 Warehouse | yes | FR-WH-002 |
| `aisle` Aisle | Data |  |  | FR-WH-002 |
| `rack` Rack | Data |  |  | FR-WH-002 |
| `shelf` Shelf | Data |  |  | FR-WH-002 |

### KNIT 360 Putaway Task (record)

Naming: `PUT-.YYYY.-.####`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `goods_receipt` Goods Receipt | Link | KNIT 360 Goods Receipt | yes | FR-WH-003 / FR-INV-002 |
| `quality_inspection` Quality Inspection | Link | KNIT 360 Quality Inspection |  | FR-WH-003 / FR-INV-002 |
| `company` Company | Link | KNIT 360 Company | yes | FR-WH-003 / FR-INV-002 |
| `item_code` Item Code | Data |  |  | FR-WH-003 / FR-INV-002 |
| `accepted_qty` Accepted Quantity | Float |  |  | FR-WH-003 / FR-INV-002 |
| `target_bin` Target Bin | Link | KNIT 360 Bin |  | FR-WH-003 / FR-INV-002 |
| `knit360_business_status` Business Status | Select | Task Generated / Assigned / Moving / Completed / Binned / Cancelled |  | FR-WH-003 / FR-INV-002 |

### KNIT 360 Warehouse (record)

Naming: `field:warehouse_name`
Roles: System Manager

| Field | Type | Options | Required | Traces to |
| --- | --- | --- | --- | --- |
| `warehouse_name` Warehouse Name | Data |  | yes | FR-WH-001 |
| `company` Company | Link | KNIT 360 Company | yes | FR-WH-001 |
| `parent_warehouse` Parent Warehouse | Link | KNIT 360 Warehouse |  | FR-WH-001 |
| `location` Location | Link | KNIT 360 Location |  | FR-WH-001 |
