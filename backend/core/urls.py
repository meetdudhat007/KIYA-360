from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter(trailing_slash=False)
router.register("companies", views.CompanyViewSet)

urlpatterns = router.urls
