from django.apps import apps
from django.contrib import admin

for model in apps.get_app_config("crm").get_models():
    admin.site.register(model)
