from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from accounts.views import Users
from core.activity import Activity, Bell, Search
from core.desk import Desk
from core.reports import Report
from core.views import CompanyViewSet
from crm.views import ROUTES as CRM
from finance.views import ROUTES as FINANCE
from hr.views import ROUTES as HR
from buying.views import ROUTES as BUYING
from masters.views import ROUTES as MASTERS
from production.views import ROUTES as PRODUCTION
from sales.views import ROUTES as SALES
from service.views import ROUTES as SERVICE
from stock.views import ROUTES as STOCK

# Every record type's API lives under /api/<route>. The generic screens
# find a link field's target through route_of(), so a route is declared
# once, here.
router = DefaultRouter(trailing_slash=False)
router.register("users", Users)
router.register("companies", CompanyViewSet)
for route, viewset in {**MASTERS, **CRM, **STOCK, **FINANCE, **SALES, **BUYING, **PRODUCTION, **SERVICE, **HR}.items():
    router.register(route, viewset)


def route_of(model):
    for prefix, viewset, _ in router.registry:
        if viewset.queryset.model is model:
            return prefix
    return None


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/", include("accounts.urls")),
    path("api/activity", Activity.as_view()),
    path("api/bell", Bell.as_view()),
    path("api/search", Search.as_view()),
    path("api/desk", Desk.as_view()),
    path("api/reports/<slug:name>", Report.as_view()),
    path("api/", include(router.urls)),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
