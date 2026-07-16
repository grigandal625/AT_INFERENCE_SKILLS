from django.urls import include
from django.urls import path

from at_inference_skills.apps.knowledge_base.views import KnowledgeBaseViewSet
from at_inference_skills.apps.knowledge_base.views import RuleViewSet
from at_inference_skills.utils.routers import DefaultRouter
from at_inference_skills.utils.routers import NestedDefaultRouter

router = DefaultRouter()
router.register(r"knowledge_bases", KnowledgeBaseViewSet,
                basename="knowledge_bases")

rules_router = NestedDefaultRouter(
    router, r"knowledge_bases", lookup="knowledge_base")
rules_router.register(r"rules", RuleViewSet, basename="rules")

urlpatterns = [
    path(r'', include(router.urls)),
    path(r'', include(rules_router.urls)),
]
