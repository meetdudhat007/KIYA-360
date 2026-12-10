from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class KnitUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("KNIT 360", {"fields": ("mobile_no",)}),)
    list_display = ("email", "first_name", "last_name", "is_active", "is_superuser")
    ordering = ("email",)
