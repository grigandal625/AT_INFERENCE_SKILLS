from adrf import serializers
from adrf.fields import SerializerMethodField
from adrf.serializers import Serializer

from at_inference_skills.apps.knowledge_base.inference.solver import TDirectStep
from at_inference_skills.apps.knowledge_base.inference.solver import TReachGoalStep
from at_inference_skills.apps.knowledge_base.inference.solver import TSelectGoalStep


class TFactSerializer(Serializer):
    name = serializers.CharField()


class TGoalSerializer(Serializer):
    fact = TFactSerializer()


class TConditionSerializer(Serializer):
    fact = TFactSerializer()
    ca = serializers.FloatField()
    number = serializers.IntegerField()


class TConclusionSerializer(Serializer):
    fact = TFactSerializer()
    ca = serializers.FloatField()


class TConditionSetSerializer(Serializer):
    conditions = TConditionSerializer(many=True)


class TConclusionSetSerializer(Serializer):
    conclusions = TConclusionSerializer(many=True)


class TRuleSerializer(Serializer):
    number = serializers.IntegerField()
    condition = TConditionSetSerializer()
    conclusion = TConclusionSetSerializer()
    ca = serializers.IntegerField()


class TFactInstanceSerializer(Serializer):
    fact = TFactSerializer()
    cf = serializers.FloatField()


class TFactInstanceSetSerializer(Serializer):
    fact_instances = TFactInstanceSerializer(many=True)


class TStepSerializer(Serializer):
    current_working_memmory = TFactInstanceSetSerializer(
        required=False, allow_null=True)
    fired_rules = TRuleSerializer(many=True, required=False, allow_null=True)
    conflict_rules = TRuleSerializer(
        many=True, required=False, allow_null=True)
    selected_rule = TRuleSerializer(required=False, allow_null=True)
    working_memmory_change = TFactInstanceSetSerializer(
        required=False, allow_null=True)
    goal = TGoalSerializer(required=False, allow_null=True)
    conflict_subgoals = TGoalSerializer(
        many=True, required=False, allow_null=True)
    goal_stack = TGoalSerializer(many=True, required=False, allow_null=True)

    step_type = SerializerMethodField()

    def get_step_type(self, value):
        if isinstance(value, TReachGoalStep):
            return 3
        elif isinstance(value, TSelectGoalStep):
            return 2
        elif isinstance(value, TDirectStep):
            return 1
        return 0


class TTraceSerializer(Serializer):
    steps = TStepSerializer(many=True)
