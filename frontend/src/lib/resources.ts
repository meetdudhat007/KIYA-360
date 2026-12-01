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
    title: "Stock",
    items: [
      { route: "items", label: "Items" },
      { route: "product-builds", label: "Product Builds" },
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
