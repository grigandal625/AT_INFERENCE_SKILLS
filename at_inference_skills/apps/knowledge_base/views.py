import logging

from adrf import mixins
from adrf import viewsets
from asgiref.sync import sync_to_async
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from drf_spectacular.utils import OpenApiParameter
from rest_framework import response
from rest_framework.decorators import action
from rest_framework.filters import SearchFilter
from rest_framework.permissions import IsAuthenticated

from at_inference_skills.apps.knowledge_base.inference import kb_graph
from at_inference_skills.apps.knowledge_base.inference.kb_graph_serializers import KBGraphReadSerializer
from at_inference_skills.apps.knowledge_base.models import KnowledgeBase
from at_inference_skills.apps.knowledge_base.models import Rule
from at_inference_skills.apps.knowledge_base.serializers import KnowledgeBaseSerializer
from at_inference_skills.apps.knowledge_base.serializers import RuleSerializer
from at_inference_skills.utils.filters import ByUserIdFilter
from at_inference_skills.utils.mixins import ComponentMixin

logger = logging.getLogger(__name__)


class KnowledgeBaseViewSet(viewsets.ModelViewSet, ComponentMixin):
    queryset = KnowledgeBase.objects.all()
    serializer_class = KnowledgeBaseSerializer
    filter_backends = [ByUserIdFilter, SearchFilter]
    search_fields = ['name', 'username']
    permission_classes = [IsAuthenticated]

    async def perform_acreate(self, serializer: KnowledgeBaseSerializer):
        return await serializer.asave(
            user_id=self.request.user.id,
            username=self.request.user.username
        )

    async def aget_object(self) -> KnowledgeBase:
        return await super().aget_object()

    @extend_schema(parameters=[
        OpenApiParameter('fact_x_delta', OpenApiTypes.INT),
        OpenApiParameter('fact_y_delta', OpenApiTypes.INT),
        OpenApiParameter('rule_x_delta', OpenApiTypes.INT),
        OpenApiParameter('rule_y_delta', OpenApiTypes.INT),
        OpenApiParameter('x_distance', OpenApiTypes.INT),
        OpenApiParameter('y_distance', OpenApiTypes.INT)
    ])
    @action(methods=['GET'], detail=True, serializer_class=KBGraphReadSerializer)
    async def graph(self, request, *args, **kwargs):
        instance = await self.aget_object()
        data = await sync_to_async(self.get_graph_data)(instance)
        return response.Response(data=data)

    def get_graph_data(self, instance: KnowledgeBase):
        graph = kb_graph.TKBGraph(instance)
        graph.fact_x_delta = int(self.request.GET.get(
            'fact_x_delta', graph.fact_x_delta))
        graph.fact_y_delta = int(self.request.GET.get(
            'fact_y_delta', graph.fact_y_delta))
        graph.rule_x_delta = int(self.request.GET.get(
            'rule_x_delta', graph.rule_x_delta))
        graph.rule_y_delta = int(self.request.GET.get(
            'rule_y_delta', graph.rule_y_delta))
        graph.x_distance = int(self.request.GET.get(
            'x_distance', graph.x_distance))
        graph.y_distance = int(self.request.GET.get(
            'y_distance', graph.y_distance))
        data = graph.graph
        data['id'] = instance.pk
        data['name'] = instance.name
        return data


class RuleViewSet(
    viewsets.GenericViewSet,
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    ComponentMixin
):
    queryset = Rule.objects.all()
    serializer_class = RuleSerializer

    filter_backends = [ByUserIdFilter]
    user_id_field = 'knowledge_base__user_id'

    permission_classes = [IsAuthenticated]

    async def aget_queryset(self):
        queryset = await super().aget_queryset()
        queryset = queryset.filter(
            knowledge_base__pk=self.kwargs.get('knowledge_base_pk'))
        return queryset

    async def perform_acreate(self, serializer: RuleSerializer):
        knowledge_base = await KnowledgeBase.objects.aget(pk=self.kwargs.get('knowledge_base_pk'))
        return await serializer.asave(knowledge_base=knowledge_base)

    async def perform_adestroy(self, instance: Rule):
        deleted_number = instance.number
        kb = instance.knowledge_base
        result = await super().perform_adestroy(instance)
        async for rule in Rule.objects.filter(number__gt=deleted_number, knowledge_base=kb):
            rule.number -= 1
            await rule.asave()
        return result
