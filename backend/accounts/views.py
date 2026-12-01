"""Signing in and out. Sessions, not tokens: the browser only talks to the
Next.js app, which forwards /api here, so a cookie is same-origin."""

from django.contrib.auth import authenticate, login, logout
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework import filters, serializers, status, viewsets
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from core.api import KnitMetadata, Pages

from .models import User


def describe(user):
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "mobile_no": user.mobile_no,
        "roles": user.roles(),
        "is_superuser": user.is_superuser,
    }


@method_decorator(ensure_csrf_cookie, name="dispatch")
class Csrf(APIView):
    """Sets the CSRF cookie the sign-in form must send back."""

    permission_classes = [AllowAny]

    def get(self, request):
        return Response({"ok": True})


class Credentials(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(trim_whitespace=False)


@method_decorator(csrf_protect, name="dispatch")
class Login(APIView):
    """CSRF-protected even though nobody is signed in yet, so another site
    cannot sign a visitor into an account of its choosing."""

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request):
        credentials = Credentials(data=request.data)
        credentials.is_valid(raise_exception=True)
        user = authenticate(
            request,
            username=credentials.validated_data["email"],
            password=credentials.validated_data["password"],
        )
        if user is None:
            return Response(
                {"detail": "That email and password do not match an active account."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        login(request, user)
        return Response(describe(user))


class Logout(APIView):
    def post(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class Me(APIView):
    def get(self, request):
        return Response(describe(request.user))


class UserSerializer(serializers.ModelSerializer):
    display = serializers.ReadOnlyField(source="full_name")

    class Meta:
        model = User
        fields = ["id", "display", "email", "first_name", "last_name", "mobile_no", "is_active"]


class Users(viewsets.ReadOnlyModelViewSet):
    """People who can sign in, for link fields such as an employee's login.
    Read-only: accounts are made and changed in the admin for now."""

    queryset = User.objects.filter(is_active=True).order_by("email")
    serializer_class = UserSerializer
    metadata_class = KnitMetadata
    pagination_class = Pages
    filter_backends = [filters.SearchFilter]
    search_fields = ["email", "first_name", "last_name"]
    title = "User"
    list_display = ["email", "first_name", "last_name"]
