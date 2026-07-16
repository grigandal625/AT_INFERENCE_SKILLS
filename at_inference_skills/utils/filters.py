from adrf import viewsets
from django.db.models import QuerySet
from drf_spectacular.extensions import OpenApiFilterExtension
from rest_framework.filters import BaseFilterBackend

from at_inference_skills.utils.mixins import ComponentMixin


class ByAuthTokenFilter(BaseFilterBackend):
    required_for_detail = True

    def filter_queryset(
        self,
        request,
        queryset: QuerySet,
        view: viewsets.GenericViewSet | ComponentMixin,
    ):
        user_id = view.user_id
        filter_kwargs = {
            view.user_id_field: user_id
        }
        return queryset.filter(**filter_kwargs)


class ByAuthTokenFilterExtension(OpenApiFilterExtension):
    target_class = "at_tutoring_skills.apps.skills.filters.ByAuthTokenFilter"

    def get_schema_operation_parameters(self, auto_schema, *args, **kwargs):
        return [
            {
                "name": "auth_token",
                "in": "query",
                "required": True,
                "description": "Authentication token to filter by user",
                "schema": {
                    "type": "string",
                    "example": "abc123def456"
                },
                "style": "form",
                "explode": False
            }
        ]
