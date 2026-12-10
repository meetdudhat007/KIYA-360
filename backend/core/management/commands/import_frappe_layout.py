"""Copy each old Frappe DocType's form and list layout into core/frappe_layout.json.

The Django screens draw forms and lists the way the Frappe build did (DEC-066):
the same tabs, sections, columns, labels, descriptions, list columns and
standard filters. Those all lived in the DocType JSON files of the last Frappe
version (commit 142c5cc, backend/knit360_core). This reads them once and writes
what the frontend needs, keyed by Django model (app_label.model_name).

A Frappe field whose name differs in Django is mapped only where the rename is
mechanical (item_code -> item, parent_<x> -> parent,
knit360_business_status -> status); any other unmatched field
is left out and listed in the output so nothing is dropped silently.

Each governed DocType also carries its status flow from the old business
status engine (business_status/model.py): the happy path that picks the
primary status button, and the statuses that lock the document.

    manage.py import_frappe_layout <path to knit360_core app folder>
"""

import json
from pathlib import Path

from django.apps import apps
from django.core.management.base import BaseCommand

BREAKS = {"Section Break", "Column Break", "Tab Break"}
SKIP = {"lft", "rgt", "old_parent"}
FIELD_KEYS = ("label", "fieldtype", "options", "description", "reqd", "bold", "read_only", "hidden",
              "in_list_view", "in_standard_filter", "columns", "depends_on", "default", "collapsible")
OUT = Path(__file__).resolve().parents[2] / "frappe_layout.json"


def field_names(model):
    names = set()
    for field in model._meta.get_fields():
        names.add(field.name)
        if hasattr(field, "attname"):
            names.add(field.attname)
    return names


def mapped(fieldname, names):
    if fieldname in names:
        return fieldname
    if fieldname == "item_code" and "item" in names:
        return "item"
    if fieldname.startswith("parent_") and "parent" in names:
        return "parent"
    # The lead's child tables carry shorter names here.
    renamed = {"contact_persons": "persons", "lead_access": "access"}.get(fieldname)
    if renamed in names:
        return renamed
    # The business status (CD-002) is the record's status here.
    if fieldname == "knit360_business_status" and "status" in names:
        return "status"
    return None


class Command(BaseCommand):
    help = __doc__.splitlines()[0]

    def add_arguments(self, parser):
        parser.add_argument("app_folder")

    def handle(self, app_folder, **options):
        models = {model.__name__.lower(): model for model in apps.get_models()}
        engine = {}
        exec((Path(app_folder) / "business_status" / "model.py").read_text(encoding="utf-8"), engine)
        flows = {
            doctype: {"happy_path": list(cycle.happy_path), "locking": sorted(cycle.submitted_states)}
            for doctype, cycle in engine["REGISTRY"].items()
        }
        layouts, unmatched = {}, {}
        for path in sorted(Path(app_folder).glob("*/doctype/*/*.json")):
            doc = json.loads(path.read_text(encoding="utf-8"))
            if doc.get("doctype") != "DocType":
                continue
            name = doc["name"].removeprefix("KNIT 360 ")
            model = models.get(name.replace(" ", "").lower())
            if model is None:
                unmatched[name] = "no Django model"
                continue
            names = field_names(model)
            tabs, fields, dropped = [], {}, []
            tab = section = column = None

            def new_tab(label=""):
                nonlocal tab, section, column
                tab = {"label": label, "sections": []}
                tabs.append(tab)
                section = column = None

            def new_section(df=None):
                nonlocal section, column
                if tab is None:
                    new_tab()
                df = df or {}
                section = {key: df[key] for key in ("label", "collapsible", "description", "hide_border") if df.get(key)}
                section["columns"] = []
                tab["sections"].append(section)
                column = None

            def new_column(df=None):
                nonlocal column
                if section is None:
                    new_section()
                column = {"fields": []}
                if df and df.get("label"):
                    column["label"] = df["label"]
                section["columns"].append(column)

            for df in doc["fields"]:
                kind = df["fieldtype"]
                if kind == "Tab Break":
                    new_tab(df.get("label", ""))
                elif kind == "Section Break":
                    new_section(df)
                elif kind == "Column Break":
                    new_column(df)
                elif df["fieldname"] in SKIP:
                    continue
                else:
                    target = mapped(df["fieldname"], names)
                    if target is None:
                        dropped.append(df["fieldname"])
                        continue
                    if column is None:
                        new_column()
                    column["fields"].append(target)
                    fields[target] = {key: df[key] for key in FIELD_KEYS if df.get(key) not in (None, "", 0)}
            # Drop empty columns and sections left by unmatched fields.
            for tab_ in tabs:
                for section_ in tab_["sections"]:
                    section_["columns"] = [c for c in section_["columns"] if c["fields"]]
                tab_["sections"] = [s for s in tab_["sections"] if s["columns"]]
            tabs = [t for t in tabs if t["sections"]]
            keys = ("module", "description", "title_field", "search_fields", "sort_field", "sort_order", "image_field", "istable",
                    "is_submittable", "quick_entry", "track_changes", "editable_grid", "show_title_field_in_link")
            layouts[model._meta.label_lower] = {
                "doctype": doc["name"],
                **{key: doc[key] for key in keys if doc.get(key) not in (None, "", 0)},
                "tabs": tabs,
                "fields": fields,
                **({"status_flow": flows[doc["name"]]} if doc["name"] in flows else {}),
            }
            if dropped:
                unmatched[name] = dropped
        OUT.write_text(json.dumps({"layouts": layouts, "not_copied": unmatched}, indent=1, sort_keys=True) + "\n",
                       encoding="utf-8")
        self.stdout.write(f"{len(layouts)} layouts written to {OUT.name}; {len(unmatched)} with fields not copied.")
