from rest_framework import serializers

from .api import RecordViewSet
from .models import Company


class CompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        exclude = ["created_by", "updated_by"]


class CompanyViewSet(RecordViewSet):
    """FR-PADM-1.1.1. Every signed-in person reads it, because documents print
    from it; only a System Manager changes it."""

    queryset = Company.objects.all()
    serializer_class = CompanySerializer
