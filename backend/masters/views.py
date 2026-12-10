"""One viewset per master: its list columns, search fields and title. The
fields and the form come from the model (core.api)."""

from core.api import RecordViewSet

from . import models as m


def viewset(model, title, list_display, search_fields, ordering=None):
    return type(
        f"{model.__name__}ViewSet",
        (RecordViewSet,),
        {
            "queryset": model.objects.all(),
            "title": title,
            "list_display": list_display,
            "search_fields": search_fields,
            "ordering_fields": "__all__",
            **({"ordering": ordering} if ordering else {}),
        },
    )


ROUTES = {
    "branches": viewset(m.Branch, "Branch", ["branch_name", "company", "contact"], ["branch_name"]),
    "business-units": viewset(m.BusinessUnit, "Business Unit", ["business_unit_name", "company", "product_line"], ["business_unit_name"]),
    "departments": viewset(m.Department, "Department", ["department_name", "company", "head", "reporting_line"], ["department_name"]),
    "designations": viewset(m.Designation, "Designation", ["designation_name", "description"], ["designation_name"]),
    "divisions": viewset(m.Division, "Division", ["division_name", "company", "business_area"], ["division_name"]),
    "locations": viewset(m.Location, "Location", ["location_name", "company", "location_type"], ["location_name"]),
    "employees": viewset(
        m.Employee, "Employee",
        ["code", "employee_name", "designation", "department", "branch", "is_active"],
        ["employee_name", "code", "employee_number", "email", "phone"],
    ),
    "incoterms": viewset(m.Incoterm, "Incoterm", ["code", "title"], ["code", "title"]),
    "terms-and-conditions": viewset(m.TermsAndConditions, "Terms and Conditions", ["title", "applies_to", "disabled"], ["title"]),
    "uoms": viewset(m.UOM, "Unit of Measure", ["uom_name", "symbol", "category", "must_be_whole_number", "disabled"], ["uom_name", "symbol"]),
    "uom-conversions": viewset(m.UOMConversion, "Unit Conversion", ["from_uom", "factor", "to_uom"], ["from_uom__uom_name", "to_uom__uom_name"]),
}
