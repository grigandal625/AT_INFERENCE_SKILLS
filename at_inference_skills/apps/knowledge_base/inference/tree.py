from typing import TypedDict

from at_inference_skills.apps.knowledge_base.inference import classes


class TGoalMap:
    knowledge_base = None
    all_goals = None

    def __init__(self, knowledge_base: classes.TKnowledgeBase):
        self.all_goals = []
        self.knowledge_base = knowledge_base
        self.build()

    def build(self):
        for r in self.knowledge_base.rules:
            for p in r.condition.conditions:
                g = self.get_or_create_goal_by_fact(p.fact)
                if not g.builded:
                    g.build_sub_goals()
            for c in r.conclusion.conclusions:
                g = self.get_or_create_goal_by_fact(c.fact)
                if not g.builded:
                    g.build_sub_goals()

    def get_goal_by_fact(self, fact: classes.TFact) -> 'TGoal':
        filtered = [g for g in self.all_goals if g.fact == fact]
        return filtered[0] if len(filtered) else None

    def get_or_create_goal_by_fact(self, fact: classes.TFact) -> 'TGoal':
        goal = self.get_goal_by_fact(fact)
        if goal:
            return goal
        return TGoal(fact, self)

    def reset(self):
        for g in self.all_goals:
            g.watched = False


class ConditionDict(TypedDict):
    condition: classes.TCondition
    rule: classes.TRule


class TGoal:
    fact = None
    deducing_rules = None
    sub_goals = None
    goal_map = None
    builded = False
    watched = False

    def __init__(self, fact: classes.TFact, goal_map: TGoalMap):
        self.sub_goals = []
        self.deducing_rules = []
        self.fact = fact
        self.goal_map = goal_map
        self.deducing_rules = self.goal_map.knowledge_base.get_deducing_rules(
            fact)
        self.goal_map.all_goals.append(self)
        self.sub_goals = []

    def build_sub_goals(self):
        for r in self.deducing_rules:
            for p in r.condition.conditions:
                g = self.goal_map.get_or_create_goal_by_fact(p.fact)
                self.sub_goals.append(g)
        self.builded = True

    def get_sub_goal_by_fact(self, fact: classes.TFact):
        filtered = [g for g in self.sub_goals if g.fact == fact]
        return filtered[0] if len(filtered) else None

    def get_free_subgoals(self, wm: classes.TWorkingMemory):
        return [
            g for g in self.sub_goals
            if not g.is_reached(wm) and not g.watched
        ]

    @property
    def all_conditions(self) -> list[ConditionDict]:
        conditions = []
        for r in self.deducing_rules:
            conditions += [
                {
                    'condition': p,
                    'rule': r
                }
                for p in r.condition.conditions
                if not self.goal_map.get_goal_by_fact(p.fact).watched
            ]
        return conditions

    @property
    def max_ca_condition(self) -> ConditionDict:
        conditions = sorted(self.all_conditions, key=lambda p: (
            p['rule'].ca, -p['rule'].number, p['condition'].ca, -p['condition'].number), reverse=True)
        return conditions[0] if len(conditions) else None

    @property
    def max_ca_sub_goal(self):
        p = self.max_ca_condition
        return self.get_sub_goal_by_fact(p['condition'].fact) if p else None

    @property
    def fact_uses(self):
        return self.goal_map.knowledge_base.count_fact_uses(self.fact)

    @property
    def kb(self):
        return self.goal_map.knowledge_base

    @property
    def max_use_sub_goal(self):
        conditions = sorted(self.all_conditions, key=lambda p: (
            self.kb.count_fact_uses(p['condition'].fact),
            len(p['rule'].condition.conditions) +
            len(p['rule'].conclusion.conclusions),
            -p['rule'].number,
            -p['condition'].number
        ), reverse=True)
        return self.get_sub_goal_by_fact(conditions[0]['condition'].fact) if len(conditions) else None

    @property
    def using_count(self):
        return self.goal_map.knowledge_base.count_fact_uses(self.fact)

    def rules_to_reach(self, wm: classes.TWorkingMemory) -> list[classes.TRule]:
        return [r for r in self.deducing_rules if r.is_feasible(wm)]

    def is_reacheble(self, wm: classes.TWorkingMemory) -> bool:
        return bool(self.rules_to_reach(wm))

    def is_reached(self, wm: classes.TWorkingMemory) -> bool:
        return wm.has_fact(self.fact)

    def __str__(self) -> str:
        return self.fact.name

    def __eq__(self, other):
        if isinstance(other, TGoal):
            return self.fact == other.fact
        return False
