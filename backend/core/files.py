from django.http import FileResponse, Http404
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from core.audit import AuditService


class SecureFileAPIView(APIView):
    """Authenticated, role-checked download of uploaded files. Media is never served publicly."""

    permission_classes = [IsAuthenticated]

    @staticmethod
    def sources():
        from patients import views as pv
        from radiology import views as rv
        return {"patient-document": (pv.PatientDocumentCollectionAPIView, "file"),
                "radiology-image": (rv.RadiologyImageCollectionAPIView, "image")}

    def get(self, request, kind, pk):
        entry = self.sources().get(kind)
        if entry is None:
            raise Http404
        view_cls, field = entry
        from accounts.roles import Role
        user = request.user
        if not (user.role == Role.SUPER_ADMIN or user.is_superuser or user.role in view_cls.read_roles):
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("Your role is not permitted to perform this action.")
        view = view_cls()
        try:
            obj = view.scoped_queryset(request).get(pk=pk)
        except view_cls.model.DoesNotExist:
            raise Http404
        f = getattr(obj, field)
        if not f:
            raise Http404
        AuditService.log(request, "file_download", view_cls.model.__name__, pk)
        return FileResponse(f.open("rb"), as_attachment=True, filename=f.name.split("/")[-1])
