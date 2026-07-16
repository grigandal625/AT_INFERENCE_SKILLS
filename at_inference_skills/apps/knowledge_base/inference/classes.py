class TFact:
    name = None

    def __init__(self, name):
        self.name = name

    def __str__(self):
        return f'{self.name}'

    def __eq__(self, o: object) -> bool:
        if isinstance(o, TFact):
            return TFact.facts_are_equal(self, o)
        return super().__eq__(o)

    @staticmethod
    def facts_are_equal(fact1, fact2):  # Сравнение фактов
        return fact1.name == fact2.name

    @property
    def __dict__(self):
        return {'name': self.name}

    @staticmethod
    def get_name_by_id(id, json: dict):
        return [f.name for f in json.knowledge_base.facts if f.id == id][0]


class TFactInstance:
    fact = None
    cf = None

    def __init__(self, fact=None, name=None, cf=None):
        if (fact is None) and (name is None):
            raise ValueError('Not None fact or name expected')
        if (cf is None) or (cf > 1) or (cf < -1):
            raise ValueError('Not None float cf between [-1, 1] expected')
        self.fact = TFact(fact.name if fact else name)
        self.cf = cf

    def __str__(self):
        return f'{self.fact} ({self.cf})'

    def __eq__(self, o: object) -> bool:
        if isinstance(o, TFactInstance):
            return (o.fact == self.fact) and (o.cf == self.cf)
        return False

    @property
    def __dict__(self):
        return {'cf': self.cf, 'fact': self.fact.__dict__}


class TFactInstanceSet:
    fact_instances = []

    def __init__(self, *fact_instances):
        self.fact_instances = [
            f for f in fact_instances if isinstance(f, TFactInstance)]

    def has_fact_instance(self, instance: TFactInstance):
        return instance in self.fact_instances

    def has_fact(self, fact: TFact):
        return bool(len([instance for instance in self.fact_instances if instance.fact == fact]))

    def get_instance_by_fact(self, fact: TFact):
        return self.get_instance_by_fact_name(fact.name)

    def get_instance_by_fact_name(self, name: str):
        filtered = [
            instance for instance in self.fact_instances if instance.fact.name == name]
        if len(filtered):
            return filtered[0]

    def __str__(self):
        return ' '.join([str(instance) for instance in self.fact_instances])

    def __eq__(self, o: object) -> bool:
        if isinstance(o, TFactInstanceSet):
            for f in self.fact_instances:
                if not o.has_fact_instance(f):
                    return False
            for f in o.fact_instances:
                if not self.has_fact_instance(f):
                    return False
            return True
        return False

    @property
    def __dict__(self):
        return [instance.__dict__ for instance in self.fact_instances]


class TWorkingMemory(TFactInstanceSet):

    def add_fact_instance(self, instance, confirm_avidence=False):
        self.add_fact(instance.fact, instance.cf,
                      confirm_avidence=confirm_avidence)

    def add_fact(self, fact, cf, confirm_avidence=False):
        if self.has_fact(fact) and not confirm_avidence:
            return False
        cf = self.count_avidence_cf(fact, cf)
        instance = TFactInstance(fact=fact, cf=cf)
        self.fact_instances = [
            x for x in self.fact_instances if x.fact != fact] + [instance]
        return instance

    def count_avidence_cf(self, fact, cf):
        instance = self.get_instance_by_fact(fact)
        current_cf = instance.cf if instance else 0
        return cf + current_cf * (1 - abs(cf))

    def from_json(self, json: dict):
        fact = TFact()
        self.fact_instances = [TFactInstance(name=fact.get_name_by_id(
            f.fact, json), cf=f.cf) for f in json.initial_working_memmory]
        return self


class TCondition:
    fact = None
    ca = None
    number = None

    def __init__(self, fact=None, name=None, ca=None, number=None):
        if (fact is None) and (name is None):
            raise ValueError('Not None fact or name expected')
        if (ca is None) or (ca > 1) or (ca < -1):
            raise ValueError('Not None float ca between [-1, 1] expected')
        self.fact = TFact(fact.name if fact else name)
        self.ca = ca
        self.number = number

    def __str__(self):
        return f'{self.fact} ({self.ca})'

    def __eq__(self, o: object) -> bool:
        if isinstance(o, TCondition):
            return (o.fact == self.fact) and (o.ca == self.ca) and (o.number == self.number)
        return False

    @property
    def __dict__(self):
        return {'fact': self.fact.__dict__, 'ca': self.ca, 'number': self.number}


class TConditionSet:
    conditions = []

    def __init__(self, *conditions):
        self.conditions = [p for p in sorted(
            [pr for pr in conditions if isinstance(pr, TCondition)], key=lambda pr: pr.number)]

    def has_condition(self, condition: TCondition):
        return condition in self.conditions

    def has_fact(self, fact: TFact):
        return bool(len([condition for condition in self.conditions if condition.fact == fact]))

    def get_condition_by_fact(self, fact: TFact):
        return self.get_condition_by_fact_name(fact.name)

    def get_condition_by_fact_name(self, name: str):
        filtered = [
            condition for condition in self.conditions if condition.fact.name == name]
        if len(filtered):
            return filtered[0]

    def __str__(self):
        return ' '.join([str(condition) for condition in self.conditions])

    def __eq__(self, o: object) -> bool:
        if isinstance(o, TConditionSet):
            for p in self.conditions:
                if not o.has_condition(p):
                    return False
            for p in o.conditions:
                if not self.has_condition(p):
                    return False
            return True
        return False

    def from_json(self, condition: list, json: dict):
        fact = TFact()
        self.conditions = [TCondition(name=fact.get_name_by_id(
            id=p.fact, json=json), ca=p.ca, number=p.number) for p in condition]
        return self

    @property
    def __dict__(self):
        return [condition.__dict__ for condition in self.conditions]


class TConclusion:
    fact = None
    ca = None

    def __init__(self, fact=None, name=None, ca=None):
        if (fact is None) and (name is None):
            raise ValueError('Not None fact or name expected')
        if (ca is None) or (ca > 1) or (ca < -1):
            raise ValueError('Not None float ca between [-1, 1] expected')
        self.fact = TFact(fact.name if fact else name)
        self.ca = ca

    def __str__(self):
        return f'{self.fact} ({self.ca})'

    def __eq__(self, o: object) -> bool:
        if isinstance(o, TConclusion):
            return (self.fact == o.fact) and (self.ca == o.ca)
        return False

    @property
    def __dict__(self):
        return {
            'fact': self.fact.__dict__,
            'ca': self.ca
        }


class TConclusionSet:
    conclusions = []

    def __init__(self, *conclusions):
        self.conclusions = [
            p for p in conclusions if isinstance(p, TConclusion)]

    def has_conclusion(self, conclusion: TConclusion):
        return conclusion in self.conclusions

    def has_fact(self, fact: TFact):
        return bool(len([conclusion for conclusion in self.conclusions if conclusion.fact == fact]))

    def get_conclusion_by_fact(self, fact: TFact):
        return self.get_conclusion_by_fact_name(fact.name)

    def get_conclusion_by_fact_name(self, name: str):
        filtered = [
            conclusion for conclusion in self.conclusions if conclusion.fact.name == name]
        if len(filtered):
            return filtered[0]

    def __str__(self):
        return ' '.join([str(conclusion) for conclusion in self.conclusions])

    def from_json(self, conclusion: list, json: dict):
        fact = TFact()
        self.conclusions = [TConclusion(name=fact.get_name_by_id(
            id=c.fact, json=json), ca=c.ca) for c in conclusion]
        return self

    def __eq__(self, o: object) -> bool:
        if isinstance(o, TConclusionSet):
            for c in self.conclusions:
                if not o.has_conclusion(c):
                    return False
            for c in o.conclusions:
                if not self.has_conclusion(c):
                    return False
            return True
        return False

    @property
    def __dict__(self):
        return [conclusion.__dict__ for conclusion in self.conclusions]


class TRule:
    number = None
    condition = TConditionSet()
    conclusion = TConclusionSet()
    ca = None

    def __init__(self, number, condition, conclusion, ca):
        self.number = number
        self.condition = condition if isinstance(
            condition, TConditionSet) else TConditionSet(*[p for p in condition])
        self.conclusion = conclusion if isinstance(
            conclusion, TConclusionSet) else TConclusionSet(*[c for c in conclusion])
        self.ca = ca

    def __str__(self):
        return f'{self.number} ({self.ca})\n\tconditions: {self.condition}\n\tconclusions: {self.conclusion}'

    def is_feasible(self, working_memmory: TWorkingMemory):  # Проверка срабатывания правила
        return len([
            p for p in self.condition.conditions
            if working_memmory.has_fact(p.fact)
        ]) == len(self.condition.conditions)

    # Проверка факта в посылках правила
    def has_fact_in_condition(self, fact: TFact):
        return self.condition.has_fact(fact)

    # Проверка факта в заключении правила
    def has_fact_in_conclusion(self, fact: TFact):
        return self.conclusion.has_fact(fact)

    def __eq__(self, o: object) -> bool:
        if isinstance(o, TRule):
            same_number = self.number == o.number
            same_condition = self.condition == o.condition
            same_conclusion = self.conclusion == o.conclusion
            same_ca = self.ca == o.ca
            return same_number and same_condition and same_conclusion and same_ca
        return False


class TKnowledgeBase:
    rules = []

    def __init__(self, rules: list[TRule]):
        self.rules = rules

    # Вывод всех выполнимых правил
    def get_feasible_rules(self, working_memmory: TWorkingMemory):
        return [r for r in self.rules if r.is_feasible(working_memmory)]

    def count_fact_uses(self, fact: TFact):  # Подсчет встречаемости факта в БЗ
        return len([r for r in self.rules if r.has_fact_in_condition(fact) or r.has_fact_in_conclusion(fact)])

    # Проверка наличия факта в заключении правил
    def fact_is_inferable(self, fact: TFact):
        return bool(len([r for r in self.rules if r.has_fact_in_conclusion(fact)]))

    def fact_is_final(self, fact: TFact):
        return len([r for r in self.rules if r.has_fact_in_condition(fact)]) == 0

    # Проверка факта на начальность (находится только в посылках)
    def fact_is_initial(self, fact: TFact):
        return not self.fact_is_inferable(fact)

    @property
    def final_facts(self) -> list[TFact]:
        result = []
        for r in self.rules:
            for p in r.condition.conditions:
                if not len([res for res in result if res == p.fact]) and self.fact_is_final(p.fact):
                    result.append(TFact(p.fact.name))
            for c in r.conclusion.conclusions:
                if not len([res for res in result if res == c.fact]) and self.fact_is_final(c.fact):
                    result.append(TFact(c.fact.name))
        return result

    @property
    def initial_facts(self) -> list[TFact]:
        result = []
        for r in self.rules:
            for p in r.condition.conditions:
                if not len([res for res in result if res == p.fact]) and self.fact_is_initial(p.fact):
                    result.append(TFact(p.fact.name))
            for c in r.conclusion.conclusions:
                if not len([res for res in result if res == c.fact]) and self.fact_is_initial(c.fact):
                    result.append(TFact(c.fact.name))
        return result

    def get_deducing_rules(self, fact: TFact):
        return [r for r in self.rules if r.has_fact_in_conclusion(fact)]

    def from_json(self, json: dict):
        condition = TConditionSet()
        conclusion = TConclusionSet()
        self.number = [TRule(r.number, condition.from_json(r.condition, json), conclusion.from_json(
            r.conclusion, json), r.ca) for r in json.knowledge_base.rules]
        return self
