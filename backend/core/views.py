from django.core.exceptions import FieldDoesNotExist
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import models, transaction
from django.db.models import Q
from django.http import Http404
from rest_framework import status
from rest_framework import serializers as drf_serializers
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.roles import Role

from .audit import AuditService
from .permissions import RoleAccessPermission
from .registry import ResourceRegistry


class StandardPagination(PageNumberPagination):
    page_size = 25
    page_size_query_param = "page_size"
    max_page_size = 500


class ResourceBase(APIView):
    """Shared behaviour for list/detail resource views (class based, role checked on the server)."""

    model = None
    serializer_class = None
    permission_classes = [IsAuthenticated, RoleAccessPermission]
    read_roles = Role.STAFF
    write_roles = Role.ADMINS
    delete_roles = Role.ADMINS
    patient_field = None  # 'patient' -> filter patient__user=request.user; '__self__' for Patient model
    ordering = ("-id",)
    audit_reads = False

    FILTER_LOOKUPS = {"gte", "lte", "gt", "lt", "icontains", "in", "isnull", "exact"}
    RESERVED_PARAMS = {"q", "page", "page_size", "ordering", "format"}

    # ---- queryset helpers ----
    @classmethod
    def search_fields(cls):
        fields = [
            f.name for f in cls.model._meta.concrete_fields
            if isinstance(f, (models.CharField, models.EmailField)) and not f.choices
        ]
        return fields[:6]

    @classmethod
    def related_names(cls):
        names = []
        for f in cls.model._meta.concrete_fields:
            if f.is_relation and f.many_to_one or f.one_to_one:
                names.append(f.name)
                remote = f.related_model
                if any(r.name == "user" for r in remote._meta.concrete_fields):
                    names.append(f"{f.name}__user")
        return names

    def scoped_queryset(self, request):
        qs = self.model._default_manager.all()
        names = self.related_names()
        if names:
            qs = qs.select_related(*names)
        if request.user.role == Role.PATIENT:
            if self.patient_field is None:
                return qs.none()
            if self.patient_field == "__self__":
                return qs.filter(user=request.user)
            return qs.filter(**{f"{self.patient_field}__user": request.user})
        return qs

    def apply_filters(self, qs, params):
        for key, value in params.items():
            if key in self.RESERVED_PARAMS:
                continue
            name, _, lookup = key.partition("__")
            try:
                field = self.model._meta.get_field(name)
            except FieldDoesNotExist:
                continue
            if not getattr(field, "concrete", False) or field.many_to_many:
                continue
            if lookup and lookup not in self.FILTER_LOOKUPS:
                continue
            if lookup == "in":
                value = [v for v in value.split(",") if v != ""]
            elif lookup == "isnull":
                value = value.lower() == "true"
            elif isinstance(field, models.BooleanField):
                value = value.lower() in ("1", "true", "yes")
            try:
                qs = qs.filter(**{key: value})
            except (ValueError, TypeError, DjangoValidationError):
                raise drf_serializers.ValidationError({key: "Invalid filter value."})
        return qs

    def apply_search(self, qs, term):
        if not term:
            return qs
        query = Q()
        for name in self.search_fields():
            query |= Q(**{f"{name}__icontains": term})
        return qs.filter(query)

    def apply_ordering(self, qs, requested):
        if requested:
            valid = []
            for part in requested.split(","):
                bare = part.lstrip("-")
                try:
                    self.model._meta.get_field(bare)
                    valid.append(part)
                except FieldDoesNotExist:
                    continue
            if valid:
                return qs.order_by(*valid)
        return qs.order_by(*self.ordering)

    def get_object(self, request, pk):
        try:
            return self.scoped_queryset(request).get(pk=pk)
        except self.model.DoesNotExist:
            raise Http404

    def serialize(self, instance, request, many=False):
        return self.serializer_class(instance, many=many, context={"request": request})

    # ---- hooks ----
    ACTOR_FIELDS = ("created_by", "registered_by", "recorded_by", "written_by", "entered_by", "reported_by",
                    "uploaded_by", "performed_by", "received_by", "collected_by", "dispensed_by", "assessed_by",
                    "prepared_by", "transferred_by", "admitted_by", "requested_by", "assigned_by", "returned_by")
    DECISION_FIELDS = ("approved_by", "decided_by")

    def actor_kwargs(self):
        names = {f.name for f in self.model._meta.concrete_fields}
        return {name: self.request.user for name in self.ACTOR_FIELDS if name in names}

    def perform_create(self, serializer):
        return serializer.save(**self.actor_kwargs())

    def perform_update(self, serializer):
        extra = {}
        names = {f.name for f in self.model._meta.concrete_fields}
        if serializer.validated_data.get("status") in ("approved", "rejected", "doctor_approved"):
            for name in self.DECISION_FIELDS:
                if name in names:
                    extra[name] = self.request.user
        return serializer.save(**extra)

    def perform_destroy(self, instance):
        instance.delete()


class ModelCollectionAPIView(ResourceBase):
    def get(self, request):
        qs = self.scoped_queryset(request)
        qs = self.apply_filters(qs, request.query_params)
        qs = self.apply_search(qs, request.query_params.get("q"))
        qs = self.apply_ordering(qs, request.query_params.get("ordering"))
        paginator = StandardPagination()
        page = paginator.paginate_queryset(qs, request, view=self)
        return paginator.get_paginated_response(self.serialize(page, request, many=True).data)

    def post(self, request):
        serializer = self.serializer_class(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            instance = self.perform_create(serializer)
            AuditService.log(request, "create", self.model.__name__, instance.pk)
        return Response(self.serialize(instance, request).data, status=status.HTTP_201_CREATED)


class ModelDetailAPIView(ResourceBase):
    def get(self, request, pk):
        instance = self.get_object(request, pk)
        if self.audit_reads:
            AuditService.log(request, "read", self.model.__name__, instance.pk)
        return Response(self.serialize(instance, request).data)

    def _update(self, request, pk, partial):
        instance = self.get_object(request, pk)
        serializer = self.serializer_class(instance, data=request.data, partial=partial, context={"request": request})
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            instance = self.perform_update(serializer)
            AuditService.log(request, "update", self.model.__name__, instance.pk,
                             detail={"fields": list(request.data.keys()) if hasattr(request.data, "keys") else []})
        return Response(self.serialize(instance, request).data)

    def put(self, request, pk):
        return self._update(request, pk, partial=False)

    def patch(self, request, pk):
        return self._update(request, pk, partial=True)

    def delete(self, request, pk):
        instance = self.get_object(request, pk)
        with transaction.atomic():
            AuditService.log(request, "delete", self.model.__name__, instance.pk)
            self.perform_destroy(instance)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ResourceSchemaAPIView(APIView):
    """Describes every resource the current user may read, so the UI builds real forms and tables."""

    permission_classes = [IsAuthenticated]

    TYPE_MAP = [
        (drf_serializers.BooleanField, "boolean"),
        (drf_serializers.ChoiceField, "choice"),
        (drf_serializers.PrimaryKeyRelatedField, "reference"),
        (drf_serializers.DateTimeField, "datetime"),
        (drf_serializers.DateField, "date"),
        (drf_serializers.TimeField, "time"),
        (drf_serializers.IntegerField, "number"),
        (drf_serializers.DecimalField, "number"),
        (drf_serializers.FloatField, "number"),
        (drf_serializers.EmailField, "email"),
        (drf_serializers.FileField, "file"),
        (drf_serializers.JSONField, "json"),
        (drf_serializers.CharField, "text"),
    ]

    def field_type(self, field):
        if isinstance(field, drf_serializers.CharField) and field.style.get("base_template") == "textarea.html":
            return "textarea"
        for klass, name in self.TYPE_MAP:
            if isinstance(field, klass):
                return name
        return "text"

    def get(self, request):
        import config.urls  # noqa: F401  (ensures every resource has been registered)

        role = request.user.role
        out = []
        for key, item in sorted(ResourceRegistry.items().items()):
            view = item["view"]
            is_super = role == Role.SUPER_ADMIN or request.user.is_superuser
            if not is_super and role not in view.read_roles:
                continue
            serializer = view.serializer_class()
            fields = []
            for name, field in serializer.fields.items():
                entry = {
                    "name": name,
                    "label": (field.label or name).replace("_", " ").title(),
                    "type": self.field_type(field),
                    "required": bool(field.required) and not field.read_only,
                    "read_only": bool(field.read_only),
                }
                if isinstance(field, drf_serializers.ChoiceField):
                    entry["choices"] = [{"value": k, "label": str(v)} for k, v in field.choices.items()]
                if isinstance(field, drf_serializers.PrimaryKeyRelatedField) and field.queryset is not None:
                    entry["related"] = ResourceRegistry.endpoint_for_model(field.queryset.model)
                fields.append(entry)
            out.append({
                "key": key, "app": item["app"], "route": item["route"],
                "title": view.model._meta.verbose_name_plural.title(),
                "can_write": is_super or role in view.write_roles,
                "can_delete": is_super or role in view.delete_roles,
                "fields": fields,
            })
        return Response(out)
