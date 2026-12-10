from django.apps import AppConfig


class CoreConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "core"

    def ready(self):
        from django.db.models.signals import post_delete, post_save

        from . import search

        post_save.connect(search.on_save, dispatch_uid="search-index-save")
        post_delete.connect(search.on_delete, dispatch_uid="search-index-delete")
