from adrf import serializers

from at_inference_skills.apps.knowledge_base.inference.classes import TConclusion
from at_inference_skills.apps.knowledge_base.inference.classes import TConclusionSet
from at_inference_skills.apps.knowledge_base.inference.classes import TCondition
from at_inference_skills.apps.knowledge_base.inference.classes import TConditionSet
from at_inference_skills.apps.knowledge_base.inference.classes import TFact
from at_inference_skills.apps.knowledge_base.inference.classes import TKnowledgeBase
from at_inference_skills.apps.knowledge_base.inference.classes import TRule


class GFactSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()

    def validate(self, attrs):
        attrs = super().validate(attrs)

        attrs['instance'] = TFact(attrs.get('name'))
        return attrs


class GRuleSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    ca = serializers.FloatField()
    number = serializers.IntegerField()
    condition = serializers.ListField(child=serializers.IntegerField())
    conclusion = serializers.ListField(child=serializers.IntegerField())


class GConditionSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    fact = serializers.IntegerField()
    ca = serializers.FloatField()
    number = serializers.IntegerField()


class GConclusionSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    fact = serializers.IntegerField()
    ca = serializers.FloatField()


class PositionSerializer(serializers.Serializer):
    x = serializers.IntegerField()
    y = serializers.IntegerField()


class NodeDataField(serializers.Serializer):
    fact = serializers.IntegerField(required=False)
    rule = serializers.IntegerField(required=False)


class EdgeDataField(serializers.Serializer):
    condition = serializers.IntegerField(required=False)
    conclusion = serializers.IntegerField(required=False)


class NodeReadSerializer(serializers.Serializer):
    id = serializers.CharField()
    type = serializers.ChoiceField(
        choices=[('fact', 'fact'), ('rule', 'rule')])
    position = PositionSerializer()
    draggable = serializers.BooleanField(default=False)
    sourcePosition = serializers.CharField(default='right')
    targetPosition = serializers.CharField(default='left')
    data = NodeDataField()


class EdgeReadSerializer(serializers.Serializer):
    id = serializers.CharField()
    type = serializers.ChoiceField(
        choices=[('condition', 'condition'), ('conclusion', 'conclusion')])
    data = EdgeDataField()


class GraphReadSerializer(serializers.Serializer):
    nodes = NodeReadSerializer(many=True)
    edges = EdgeReadSerializer(many=True)


class KBGraphReadSerializer(serializers.Serializer):
    id = serializers.IntegerField(required=False)
    name = serializers.CharField(required=False)

    facts = GFactSerializer(many=True)
    rules = GRuleSerializer(many=True)
    conditions = GConditionSerializer(many=True)
    conclusions = GConclusionSerializer(many=True)
    graph = GraphReadSerializer()
    cycles = serializers.ListField(
        child=serializers.ListField(child=serializers.IntegerField()))

    @staticmethod
    def get_by_id(arr: list, id):
        t = [a for a in arr if a['id'] == id]
        if len(t):
            return t[0]

    def validate(self, attrs):
        attrs = super().validate(attrs)

        for p in attrs['conditions']:
            fact = self.get_by_id(attrs['facts'], p['fact'])['instance']
            p['instance'] = TCondition(
                fact=fact, ca=p['ca'], number=p['number'])

        for c in attrs['conclusions']:
            fact = self.get_by_id(attrs['facts'], c['fact'])['instance']
            c['instance'] = TConclusion(fact=fact, ca=c['ca'])

        for r in attrs['rules']:
            conditions = [self.get_by_id(attrs['conditions'], p)[
                'instance'] for p in r['condition']]
            conclusions = [self.get_by_id(attrs['conclusions'], c)[
                'instance'] for c in r['conclusion']]
            r['instance'] = TRule(r['number'], TConditionSet(
                *conditions), TConclusionSet(*conclusions), r['ca'])

        attrs['instance'] = TKnowledgeBase(
            [r['instance'] for r in attrs['rules']])
        return attrs
