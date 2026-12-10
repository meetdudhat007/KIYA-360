from django.urls import path

from . import views

urlpatterns = [
    path("csrf", views.Csrf.as_view()),
    path("login", views.Login.as_view()),
    path("logout", views.Logout.as_view()),
    path("me", views.Me.as_view()),
]
