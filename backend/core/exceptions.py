from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError
from django.db.models import ProtectedError
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler


class ApiExceptionHandler:
    """Maps Django / database errors to clean JSON API errors."""

    def __call__(self, exc, context):
        if isinstance(exc, DjangoValidationError):
            detail = exc.message_dict if hasattr(exc, "error_dict") else {"detail": exc.messages}
            return Response(detail, status=status.HTTP_400_BAD_REQUEST)
        if isinstance(exc, ProtectedError):
            return Response(
                {"detail": "This record is referenced by other records and cannot be deleted."},
                status=status.HTTP_409_CONFLICT,
            )
        if isinstance(exc, IntegrityError):
            return Response(
                {"detail": "The change conflicts with an existing record (duplicate or constraint violation)."},
                status=status.HTTP_409_CONFLICT,
            )
        return exception_handler(exc, context)


api_exception_handler = ApiExceptionHandler()
