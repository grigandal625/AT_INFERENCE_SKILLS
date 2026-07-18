from adrf import fields
from adrf import serializers

from at_inference_skills.apps.knowledge_base import models


class KnowledgeBaseSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.KnowledgeBase
        fields = '__all__'
        read_only_fields = ('user_id',)


class FactField(fields.AsyncField):
    def to_representation(self, value: models.Fact):
        return value.name

    def to_internal_value(self, data):
        if not isinstance(data, str):
            raise serializers.ValidationError("Expected string.")

        return data.strip()

    async def ato_representation(self, value: models.Fact):
        return value.name

    async def ato_internal_value(self, data):
        if not isinstance(data, str):
            raise serializers.ValidationError("Expected string.")

        return data.strip()


class ConditionComponentSerializer(serializers.ModelSerializer):
    fact = FactField()
    fact_id = serializers.IntegerField(read_only=True, source='fact.id')

    class Meta:
        model = models.ConditionComponent
        exclude = 'rule',
        read_only_fields = 'number',


class ConclusionComponentSerializer(serializers.ModelSerializer):
    fact = FactField()
    fact_id = serializers.IntegerField(read_only=True, source='fact.id')

    class Meta:
        model = models.ConclusionComponent
        exclude = 'rule',


class RuleSerializer(serializers.ModelSerializer):

    condition = ConditionComponentSerializer(
        many=True,
        source='condition_components',
        required=False,
        allow_empty=False,
    )
    conclusion = ConclusionComponentSerializer(
        many=True,
        source='conclusion_components',
        required=False,
        allow_empty=False,
    )

    class Meta:
        model = models.Rule
        exclude = 'knowledge_base',
        read_only_fields = 'number',

    async def acreate(self, validated_data):
        condition_data = validated_data.pop("condition_components", None)
        conclusion_data = validated_data.pop("conclusion_components", None)

        rule = await super().acreate(validated_data)
        kb = rule.knowledge_base

        await self._create_components(rule, kb, condition_data, conclusion_data)

        return rule

    async def aupdate(self, instance, validated_data):
        condition_data = validated_data.pop("condition_components", None)
        conclusion_data = validated_data.pop("conclusion_components", None)

        instance = await super().aupdate(instance, validated_data)
        kb = instance.knowledge_base

        if not self.partial or condition_data is not None:
            await instance.condition_components.all().adelete()

        if not self.partial or conclusion_data is not None:
            await instance.conclusion_components.all().adelete()

        await self._create_components(instance, kb, condition_data, conclusion_data)

        return instance

    async def _create_components(self, rule, kb, condition_data, conclusion_data):
        if condition_data is not None:
            creating_conditions = []
            for i, component_data in enumerate(condition_data):
                component_data['fact'], _ = await models.Fact.objects.aget_or_create(
                    name=component_data['fact'],
                    knowledge_base=kb,
                )
                creating_conditions.append(
                    models.ConditionComponent(rule=rule, number=i+1, **component_data))

            await models.ConditionComponent.objects.abulk_create(creating_conditions)

        if conclusion_data is not None:
            creating_conclusions = []
            for component_data in conclusion_data:
                component_data['fact'], _ = await models.Fact.objects.aget_or_create(
                    name=component_data['fact'],
                    knowledge_base=kb
                )
                creating_conclusions.append(
                    models.ConclusionComponent(rule=rule, **component_data))

            await models.ConclusionComponent.objects.abulk_create(creating_conclusions)
