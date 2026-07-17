from adrf import viewsets
from django.db.models import QuerySet
from rest_framework.filters import BaseFilterBackend
from rest_framework.request import Request


class ByUserIdFilter(BaseFilterBackend):
    required_for_detail = True

    def filter_queryset(
        self,
        request: Request,
        queryset: QuerySet,
        view: viewsets.GenericViewSet,
    ):
        if not hasattr(request, 'user') or not request.user or request.user.is_anonymous:
            return queryset.none()
        user_id = request.user.id
        field = view.user_id_field if hasattr(
            view, "user_id_field") else "user_id"
        filter_kwargs = {
            field: user_id
        }
        return queryset.filter(**filter_kwargs)
