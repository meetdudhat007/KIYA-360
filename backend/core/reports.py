"""Read-only reports, each a function returning a title, columns and rows.

A module registers its reports in REPORTS; /api/reports/<name> runs one with
the query string as its filters, and the screen at /reports/<name> draws it.
"""

from rest_framework import exceptions
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

#: name -> "module.function"; each function takes the request's query params.
REPORTS = {
    "stock-balance": "stock.reports.stock_balance",
    "trial-balance": "finance.reports.trial_balance",
    "general-ledger": "finance.reports.general_ledger",
    "leave-balances": "hr.reports.leave_balances",
}


class Report(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, name):
        from importlib import import_module

        path = REPORTS.get(name)
        if path is None:
            raise exceptions.NotFound("No such report.")
        module, function = path.rsplit(".", 1)
        return Response(getattr(import_module(module), function)(request.query_params, request.user))
