from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from core.audit import AuditService
from core.views import ModelCollectionAPIView, ModelDetailAPIView

from .models import AuditLog, User
from .roles import Role
from .serializers import (AuditLogSerializer, ChangePasswordSerializer, LoginSerializer, ProfileUpdateSerializer,
                          UserSerializer, UserSummarySerializer)


class LoginAPIView(TokenObtainPairView):
    serializer_class = LoginSerializer
    permission_classes = [AllowAny]
    throttle_scope = "login"

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        if response.status_code == 200:
            user = User.objects.filter(username=request.data.get("username")).first()
            AuditService.log(request, "login", "User", user.pk if user else "", user=user)
        return response


class TokenRefreshAPIView(TokenRefreshView):
    permission_classes = [AllowAny]


class LogoutAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        token = request.data.get("refresh")
        if token:
            try:
                RefreshToken(token).blacklist()
            except TokenError:
                pass
        AuditService.log(request, "logout", "User", request.user.pk)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSummarySerializer(request.user).data)

    def patch(self, request):
        serializer = ProfileUpdateSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(UserSummarySerializer(request.user).data)


class ChangePasswordAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        if not request.user.check_password(serializer.validated_data["old_password"]):
            return Response({"old_password": "Incorrect password."}, status=status.HTTP_400_BAD_REQUEST)
        request.user.set_password(serializer.validated_data["new_password"])
        request.user.must_change_password = False
        request.user.save()
        AuditService.log(request, "password_change", "User", request.user.pk)
        return Response({"detail": "Password updated."})


class RoleListAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response([{"value": v, "label": l} for v, l in Role.CHOICES])


class UserCollectionAPIView(ModelCollectionAPIView):
    model = User
    serializer_class = UserSerializer
    read_roles = Role.ADMINS + (Role.HR_MANAGER,)
    write_roles = Role.ADMINS
    ordering = ("username",)

    def perform_create(self, serializer):
        if serializer.validated_data.get("role") == Role.SUPER_ADMIN and self.request.user.role != Role.SUPER_ADMIN:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("Only a Super Administrator can create another Super Administrator.")
        return serializer.save()


class UserDetailAPIView(ModelDetailAPIView):
    model = User
    serializer_class = UserSerializer
    read_roles = Role.ADMINS + (Role.HR_MANAGER,)
    write_roles = Role.ADMINS
    delete_roles = (Role.SUPER_ADMIN,)


class AuditLogCollectionAPIView(ModelCollectionAPIView):
    model = AuditLog
    serializer_class = AuditLogSerializer
    read_roles = Role.ADMINS
    write_roles = ()
    http_method_names = ["get", "head", "options"]
