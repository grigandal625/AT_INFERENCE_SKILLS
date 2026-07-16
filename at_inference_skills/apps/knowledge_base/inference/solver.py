from at_inference_skills.apps.knowledge_base.inference.classes import TFact
from at_inference_skills.apps.knowledge_base.inference.classes import TFactInstance
from at_inference_skills.apps.knowledge_base.inference.classes import TFactInstanceSet
from at_inference_skills.apps.knowledge_base.inference.classes import TKnowledgeBase
from at_inference_skills.apps.knowledge_base.inference.classes import TRule
from at_inference_skills.apps.knowledge_base.inference.classes import TWorkingMemory
from at_inference_skills.apps.knowledge_base.inference.constants import ConflictResolving
from at_inference_skills.apps.knowledge_base.inference.constants import GoalSelecting
from at_inference_skills.apps.knowledge_base.inference.constants import InferenceStrategy
from at_inference_skills.apps.knowledge_base.inference.tree import TGoal
from at_inference_skills.apps.knowledge_base.inference.tree import TGoalMap


class TStep:
    pass


class TDirectStep(TStep):
    current_working_memmory = None
    fired_rules = None
    conflict_rules = None
    selected_rule = None
    working_memmory_change = None

    def set_fired_rules(self, rules):
        self.fired_rules = [r for r in rules]
        return rules

    def set_conflict_rules(self, rules):
        self.conflict_rules = [r for r in rules]
        return rules

    def set_current_working_memmory(self, wm: TWorkingMemory):
        self.current_working_memmory = TWorkingMemory(
            *[TFactInstance(name=f.fact.name, cf=f.cf) for f in wm.fact_instances])

    def set_selected_rule(self, rule: TRule):
        self.selected_rule = rule
        return rule

    def set_working_memmory_change(self, instance_set: TFactInstanceSet):
        self.working_memmory_change = instance_set

    def __str__(self):
        cr = '\n\t'.join([str(r).replace('\n\t', '\n\t\t')
                         for r in self.conflict_rules])
        fr = '\n\t'.join([str(r).replace('\n\t', '\n\t\t')
                         for r in self.fired_rules])
        return f"""
wm: {self.current_working_memmory}
fired rules:
    {fr}
conflict rules:
    {cr}
selected rule: {self.selected_rule}
wm change: {self.working_memmory_change}"""

    def full_equal(self, o: object):
        if isinstance(o, TDirectStep):
            if (self.selected_rule != o.selected_rule):
                return False
            if (o.current_working_memmory != self.current_working_memmory) or (
                    o.working_memmory_change != self.working_memmory_change):
                return False
            if (len(o.conflict_rules) != len(self.conflict_rules)) or (len(o.fired_rules) != len(self.fired_rules)):
                return False
            for i, r in enumerate(self.conflict_rules):
                if o.conflict_rules[i] != r:
                    return False
            for r in self.fired_rules:
                if r not in o.fired_rules:
                    return False
            for r in o.fired_rules:
                if r not in self.fired_rules:
                    return False
            return True
        return super().__eq__(o)

    def __eq__(self, o: object) -> bool:
        if isinstance(o, TDirectStep):
            return self.selected_rule == o.selected_rule
        return super().__eq__(o)

    def __dict__(self):
        return {
            'current_working_memmory': []
        }


class TSelectGoalStep(TStep):
    goal = None
    conflict_subgoals = None
    goal_stack = None

    def set_goal_stack(self, stack):
        self.goal_stack = [g for g in stack]
        return stack

    def set_goal(self, goal: TGoal):
        self.goal = goal
        return goal

    def set_conflict_subgoals(self, subgoals):
        self.conflict_subgoals = subgoals
        return subgoals

    def __str__(self) -> str:
        sg = 'selecting previouse goal'
        if self.conflict_subgoals:
            sg = '\n\t'.join([str(g).replace('\n\t', '\n\t\t')
                             for g in self.conflict_subgoals])
        gs = ', '.join([str(g) for g in self.goal_stack])
        return f'\nconflict subgoals: {sg}\nselected subgoal: {self.goal}\ngoal stack:[{gs}]\n'

    def __eq__(self, o: object) -> bool:
        if isinstance(o, TSelectGoalStep):
            return self.goal == o.goal
        return False


class TReachGoalStep(TDirectStep, TSelectGoalStep):
    def __str__(self):
        return TDirectStep.__str__(self) + TSelectGoalStep.__str__(self)[:-1]


class TTrace:
    def __init__(self):
        self.steps = []

    def __len__(self):
        return len(self.steps)


class ConflictResolvingMethods:
    @staticmethod
    def max_ca_resolving(conflict_rules: list[TRule], solver=None) -> list[TRule]:
        return sorted(conflict_rules, key=lambda r: (-r.ca, r.number))

    @staticmethod
    def max_use_resolving(conflict_rules: list[TRule], solver=None) -> list[TRule]:
        return sorted(
            conflict_rules,
            key=lambda r: (
                len(r.condition.conditions) + len(r.conclusion.conclusions),
                -r.number
            ),
            reverse=True
        )


class GoalSelectingMethods:
    @staticmethod
    def max_ca_selecting(goal: TGoal, solver=None, to_confirm=False) -> TGoal:
        sub_goals = [g for g in goal.sub_goals if not g.watched and (
            not to_confirm and not g.is_reached(solver.working_memmory) or to_confirm)]
        facts = [g.fact for g in sub_goals]
        conditions = [
            p for p in goal.all_conditions if p['condition'].fact in facts]
        conditions = sorted(conditions, key=lambda p: (
            p['condition'].ca,
            p['rule'].ca,
            -p['rule'].number,
            -p['condition'].number
        ), reverse=True)
        if len(conditions):
            # return goal.get_sub_goal_by_fact(conditions[0]['condition'].fact)
            return conditions

    @staticmethod
    def max_use_selecting(goal: TGoal, solver=None, to_confirm=False) -> TGoal:
        sub_goals = [g for g in goal.sub_goals if not g.watched and (
            not to_confirm and not g.is_reached(solver.working_memmory) or to_confirm)]
        facts = [g.fact for g in sub_goals]
        conditions = [
            p for p in goal.all_conditions if p['condition'].fact in facts]
        conditions = sorted(conditions, key=lambda p: (
            goal.kb.count_fact_uses(p['condition'].fact),
            len(p['rule'].condition.conditions) +
            len(p['rule'].conclusion.conclusions),
            -p['rule'].number,
            -p['condition'].number
        ), reverse=True)
        if len(conditions):
            # return goal.get_sub_goal_by_fact(conditions[0]['condition'].fact)
            return conditions


class TSolver:
    knowledge_base = None
    goal_map = None
    working_memmory = TWorkingMemory()
    trace = TTrace()
    goal = None
    strategy = InferenceStrategy.direct
    conflict_resolving = ConflictResolving.max_ca
    goal_selecting = GoalSelecting.max_ca
    confirm_avidence = False

    conflict_resolvings = {
        ConflictResolving.max_ca: ConflictResolvingMethods.max_ca_resolving,
        ConflictResolving.max_use: ConflictResolvingMethods.max_use_resolving,
    }

    sub_goal_selectors = {
        GoalSelecting.max_ca: GoalSelectingMethods.max_ca_selecting,
        GoalSelecting.max_use: GoalSelectingMethods.max_use_selecting,
    }

    def __init__(
        self,
        knowledge_base: TKnowledgeBase,
        working_memmory=TWorkingMemory(),
        goal_fact=None,
        strategy=InferenceStrategy.direct,
        conflict_resolving=ConflictResolving.max_ca,
        goal_selecting=GoalSelecting.max_ca,
        confirm_avidence=False
    ):
        self.knowledge_base = knowledge_base
        self.goal_map = TGoalMap(self.knowledge_base)
        self.working_memmory = working_memmory
        self.goal = self.goal_map.get_goal_by_fact(
            goal_fact) if goal_fact else None
        self.strategy = strategy
        self.conflict_resolving = conflict_resolving
        self.goal_selecting = goal_selecting
        self.confirm_avidence = confirm_avidence

        self.fired_rules = []

    def set_goal(self, goal_fact: TFact):
        self.goal = self.goal_map.get_goal_by_fact(goal_fact)

    @property
    def rules(self):
        return self.knowledge_base.rules

    @property
    def feasible_rules(self):
        return [r for r in self.rules if r.is_feasible(self.working_memmory)]

    @property
    def conflict_rules(self):
        return TSolver.get_conflict_rules(self.feasible_rules, self.fired_rules)

    @staticmethod
    # Получение конфликтного множества правил
    def get_conflict_rules(feasible_rules, selected_rules):
        return [f for f in feasible_rules if f not in selected_rules]

    def fire_rule(self, rule: TRule):
        instances = sorted([self.working_memmory.get_instance_by_fact(
            p.fact) for p in rule.condition.conditions], key=lambda instance: instance.cf)
        # КУ посылки для коньюнкции - минимальный КУ
        condition_cf = instances[0].cf
        wm_change = TFactInstanceSet()
        for conclusion in rule.conclusion.conclusions:
            # КУ посылки умножаем на коэффициент ослабления
            cf = condition_cf * ((rule.ca + conclusion.ca) / 2)
            instance = self.working_memmory.add_fact(
                conclusion.fact, cf, confirm_avidence=self.confirm_avidence)
            if instance:
                wm_change.fact_instances.append(instance)
        return wm_change

    def make_step_direct(self):  # Шаг прямого вывода
        step = TDirectStep()
        step.set_fired_rules(self.fired_rules)

        rule_conflict_resolver = self.conflict_resolvings[self.conflict_resolving]
        resolved = rule_conflict_resolver(
            step.set_conflict_rules(self.conflict_rules), solver=self)
        if len(resolved):

            step.set_conflict_rules(resolved)
            step.set_current_working_memmory(self.working_memmory)

            selected_rule = step.set_selected_rule(resolved[0])
            step.set_working_memmory_change(self.fire_rule(selected_rule))
            self.fired_rules.append(selected_rule)

            return step

    def direct(self):  # Прямой вывод
        self.trace.steps = []
        while len(self.conflict_rules):
            self.trace.steps.append(self.make_step_direct())
        return self.trace

    def get_goal_conflict_rules(self, goal: TGoal):
        feasible_rules = goal.rules_to_reach(self.working_memmory)
        return TSolver.get_conflict_rules(feasible_rules, self.fired_rules)

    def reach_goal(self, goal: TGoal):
        step = TReachGoalStep()
        step.set_current_working_memmory(self.working_memmory)
        step.set_fired_rules(self.fired_rules)
        conflict_rules = step.set_conflict_rules(
            self.get_goal_conflict_rules(goal))
        rule_conflict_resolver = self.conflict_resolvings[self.conflict_resolving]
        resolved = rule_conflict_resolver(conflict_rules, solver=self)
        if len(resolved):
            step.set_conflict_rules(resolved)
            selected_rule = step.set_selected_rule(resolved[0])
            step.set_working_memmory_change(self.fire_rule(selected_rule))
            self.fired_rules.append(selected_rule)
        return step

    def make_reachable_step(self, goal: TGoal, goal_stack: list[TGoal]):
        goal.watched = True
        if goal.is_reached(self.working_memmory):
            if not self.confirm_avidence:
                goal_stack.pop()
                return TSelectGoalStep()

        step = self.reach_goal(goal)
        if (not self.confirm_avidence
                or not self.get_goal_conflict_rules(goal)
                or not goal.get_free_subgoals(self.working_memmory)):
            goal_stack.pop()
        return step

    def make_step_reverse(self, goal_stack: list[TGoal]):
        step = None
        goal = goal_stack[-1]
        if not len(goal.sub_goals):
            step = TSelectGoalStep()
            goal.watched = True
            goal_stack.pop(-1)

        elif len(self.get_goal_conflict_rules(goal)):
            step = self.make_reachable_step(goal, goal_stack)
        else:
            step = TSelectGoalStep()
            goal.watched = True

            if goal.is_reached(self.working_memmory) and (self.confirm_avidence) or (
                    not goal.is_reached(self.working_memmory)):

                sub_goal_selector = self.sub_goal_selectors[self.goal_selecting]
                sub_goal_list = sub_goal_selector(
                    goal, solver=self, to_confirm=self.confirm_avidence)
                if sub_goal_list:
                    step.set_conflict_subgoals([goal.get_sub_goal_by_fact(
                        gl['condition'].fact) for gl in sub_goal_list])
                    sub_goal = goal.get_sub_goal_by_fact(
                        sub_goal_list[0]['condition'].fact)
                    goal_stack.append(step.set_goal(sub_goal))
                else:
                    goal_stack.pop()
            else:
                goal_stack.pop()

        step.set_goal_stack(goal_stack)
        if len(goal_stack):
            step.set_goal(goal_stack[-1])
        return step

    def reverse(self):
        goal_stack = [self.goal]
        self.trace.steps = []
        self.goal_map.reset()
        while len(goal_stack):
            self.trace.steps.append(self.make_step_reverse(goal_stack))
        return self.trace
