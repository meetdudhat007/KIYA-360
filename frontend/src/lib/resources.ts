// The menu. Each entry is an API route under /api; its list and form are
// drawn by the generic screens in app/(app)/[resource]. A record type joins
// the menu here once its server side exists (docs/rebuild/00-plan.md).

export type NavItem = { route: string; label: string };
export type NavGroup = { title: string; items: NavItem[] };

export const NAV: NavGroup[] = [
  {
    title: "CRM",
    items: [
      { route: "leads", label: "Leads" },
      { route: "tasks", label: "My Tasks" },
      { route: "opportunities", label: "Opportunities" },
      { route: "customers", label: "Customers" },
      { route: "contacts", label: "Contacts" },
      { route: "customer-groups", label: "Customer Groups" },
      { route: "territories", label: "Territories" },
    ],
  },
  {
    title: "Sales",
    items: [
      { route: "enquiries", label: "Enquiries" },
      { route: "quotations", label: "Quotations" },
      { route: "sales-orders", label: "Sales Orders" },
      { route: "delivery-notes", label: "Delivery Notes" },
      { route: "sales-invoices", label: "Sales Invoices" },
      { route: "credit-notes", label: "Credit Notes" },
      { route: "payments", label: "Payments" },
    ],
  },
  {
    title: "Buying",
    items: [
      { route: "purchase-requisitions", label: "Purchase Requisitions" },
      { route: "rfqs", label: "Requests for Quotation" },
      { route: "supplier-quotations", label: "Supplier Quotations" },
      { route: "purchase-orders", label: "Purchase Orders" },
      { route: "goods-receipts", label: "Goods Receipts" },
      { route: "putaway-tasks", label: "Putaway Tasks" },
      { route: "supplier-invoices", label: "Supplier Invoices" },
      { route: "debit-notes", label: "Debit Notes" },
      { route: "suppliers", label: "Suppliers" },
      { route: "supplier-groups", label: "Supplier Groups" },
      { route: "sourcing-projects", label: "Sourcing Projects" },
      { route: "supplier-scorecards", label: "Supplier Scorecards" },
    ],
  },
  {
    title: "Manufacturing",
    items: [
      { route: "work-orders", label: "Work Orders" },
      { route: "boms", label: "BOMs" },
      { route: "material-plans", label: "Material Plans" },
    ],
  },
  {
    title: "Service",
    items: [
      { route: "service-requests", label: "Service Requests" },
      { route: "field-work-orders", label: "Field Work Orders" },
      { route: "service-dispatches", label: "Engineer Visits" },
      { route: "maintenance-schedules", label: "Maintenance Schedules" },
      { route: "service-contracts", label: "Warranties and Contracts" },
      { route: "assets", label: "Installed Assets" },
    ],
  },
  {
    title: "Quality",
    items: [
      { route: "quality-inspections", label: "Quality Inspections" },
      { route: "inspection-templates", label: "Inspection Templates" },
      { route: "non-conformance-reports", label: "Non Conformance Reports" },
    ],
  },
  {
    title: "Stock",
    items: [
      { route: "items", label: "Items" },
      { route: "product-builds", label: "Product Builds" },
      { route: "stock-reservations", label: "Stock Reservations" },
      { route: "reports/stock-balance", label: "Stock Balance" },
      { route: "stock-ledger", label: "Stock Ledger" },
      { route: "warehouses", label: "Warehouses" },
      { route: "bins", label: "Bins" },
      { route: "item-groups", label: "Item Groups" },
      { route: "brands", label: "Brands" },
      { route: "price-lists", label: "Price Lists" },
      { route: "item-prices", label: "Item Prices" },
    ],
  },
  {
    title: "Accounts",
    items: [
      { route: "journal-entries", label: "Journal Entries" },
      { route: "reports/trial-balance", label: "Trial Balance" },
      { route: "reports/general-ledger", label: "General Ledger" },
      { route: "accounts", label: "Chart of Accounts" },
      { route: "cost-centers", label: "Cost Centres" },
      { route: "company-accounts", label: "Company Accounts" },
      { route: "tax-templates", label: "Tax Templates" },
      { route: "payment-terms-templates", label: "Payment Terms Templates" },
      { route: "payment-terms", label: "Payment Terms" },
      { route: "modes-of-payment", label: "Modes of Payment" },
      { route: "fiscal-years", label: "Fiscal Years" },
      { route: "gl-entries", label: "GL Entries" },
    ],
  },
  {
    title: "HR",
    items: [
      { route: "leave-applications", label: "Leave Applications" },
      { route: "leave-allocations", label: "Leave Allocations" },
      { route: "reports/leave-balances", label: "Leave Balances" },
      { route: "leave-ledger", label: "Leave Ledger" },
      { route: "leave-types", label: "Leave Types" },
      { route: "leave-periods", label: "Leave Periods" },
      { route: "holiday-lists", label: "Holiday Lists" },
    ],
  },
  {
    title: "Setup",
    items: [
      { route: "companies", label: "Company" },
      { route: "branches", label: "Branches" },
      { route: "business-units", label: "Business Units" },
      { route: "divisions", label: "Divisions" },
      { route: "departments", label: "Departments" },
      { route: "designations", label: "Designations" },
      { route: "locations", label: "Locations" },
      { route: "employees", label: "Employees" },
    ],
  },
  {
    title: "Reference",
    items: [
      { route: "uoms", label: "Units of Measure" },
      { route: "uom-conversions", label: "Unit Conversions" },
      { route: "incoterms", label: "Incoterms" },
      { route: "terms-and-conditions", label: "Terms and Conditions" },
    ],
  },
];

export function labelOf(route: string) {
  for (const group of NAV) {
    const item = group.items.find((entry) => entry.route === route);
    if (item) return item.label;
  }
  return null;
}
