from adrf.routers import DefaultRouter
from adrf.routers import SimpleRouter
from rest_framework_nested.routers import NestedMixin


class NestedSimpleRouter(NestedMixin, SimpleRouter):
    """
    Nested router для adrf.
    """


class NestedDefaultRouter(NestedMixin, DefaultRouter):
    """
    Nested default router для adrf.
    """
