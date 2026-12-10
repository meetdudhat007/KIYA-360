from django.contrib import admin

from .models import Company


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ("company_name", "tax_registration_number", "default_currency")
    search_fields = ("company_name", "tax_registration_number")
