from typing import TypedDict

from django.db.models.query import QuerySet
from rest_framework import serializers

from at_inference_skills.apps.knowledge_base.models import ConclusionComponent
from at_inference_skills.apps.knowledge_base.models import ConditionComponent
from at_inference_skills.apps.knowledge_base.models import Fact
from at_inference_skills.apps.knowledge_base.models import KnowledgeBase
from at_inference_skills.apps.knowledge_base.models import Rule


class GraphFactSerializer(serializers.ModelSerializer):
    class Meta:
        model = Fact
        fields = '__all__'


class GraphConditionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ConditionComponent
        fields = '__all__'


class GraphConclusionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ConclusionComponent
        fields = '__all__'


class GraphRuleSerializer(serializers.ModelSerializer):
    condition = serializers.PrimaryKeyRelatedField(
        many=True, source='conditionrule_set', read_only=True)
    conclusion = serializers.PrimaryKeyRelatedField(
        many=True, source='conclusionrule_set', read_only=True)

    class Meta:
        model = Rule
        fields = '__all__'


class NodePositionDict(TypedDict):
    x: int
    y: int


class TKBGraph:
    kb: KnowledgeBase = None        # type: KnowledgeBase
    fact_nodes: list["TFactNode"] = []  # type: list[TFactNode]
    rule_nodes: list["TRuleNode"] = []  # type: list[TRuleNode]
    edges: list["TKBEdge"] = []       # type: list[TKBEdge]
    fact_x_delta = 0
    fact_y_delta = 0
    rule_x_delta = 0
    rule_y_delta = 0
    x_distance = 200
    y_distance = 80
    _roots: list["TFactNode"] = None
    _cycles: list[list["TKBNode"]] = None
    _all_edges = None

    def __init__(self, kb: KnowledgeBase) -> None:
        self.kb = kb
        self.fact_nodes = []
        self.rule_nodes = []
        self._roots = None
        self._cycles = None
        self.build()

    @property
    def all_nodes(self) -> list['TKBNode']:
        return self.fact_nodes + self.rule_nodes

    @property
    def all_edges(self) -> list['TKBEdge']:
        if self._all_edges is None:
            self._all_edges = []
            for node in self.all_nodes:
                for e in node.input:
                    if e not in self._all_edges:
                        self._all_edges.append(e)
                for e in node.output:
                    if e not in self._all_edges:
                        self._all_edges.append(e)
        return self._all_edges

    def has_edge(self, id: str) -> bool:
        for e in self.edges:
            if e.id == id:
                return True
        return False

    def build(self) -> None:
        self.rule_nodes = [TRuleNode(rule=rule, graph=self)
                           for rule in Rule.objects.filter(knowledge_base=self.kb)]
        self.fact_nodes = []
        for rule_node in self.rule_nodes:
            self.build_rule_node(rule_node)

    def select_node(self, selector=lambda node: True):
        for node in self.all_nodes:
            if selector(node):
                return node

    def build_rule_node(self, rule_node: 'TRuleNode'):
        for condition in ConditionComponent.objects.filter(condition=rule_node.store):
            fact_node = self.select_node(lambda node: isinstance(
                node, TFactNode) and node.store == condition.fact)
            if not fact_node:
                fact_node = TFactNode(condition.fact, graph=self)
                self.fact_nodes.append(fact_node)
            if not self.has_edge(f'{fact_node.id}-{rule_node.id}'):
                _ = TKBEdge(fact_node, rule_node)
        for conclusion in ConclusionComponent.objects.filter(conclusion=rule_node.store):
            fact_node = self.select_node(lambda node: isinstance(
                node, TFactNode) and node.store == conclusion.fact)
            if not fact_node:
                fact_node = TFactNode(conclusion.fact, graph=self)
                self.fact_nodes.append(fact_node)
            if not self.has_edge(f'{rule_node.id}-{fact_node.id}'):
                _ = TKBEdge(rule_node, fact_node)

    @property
    def cycles(self) -> list[list['TKBNode']]:
        if self._cycles is None:
            self._cycles = []
            for fact_node in self.fact_nodes:
                if fact_node.has_as_parent(fact_node):
                    new = True
                    for i, c in enumerate(self._cycles):
                        if c[0].has_as_parent(fact_node) or c[0].has_as_child(fact_node):
                            new = False
                            c = c + [fact_node]
                            self._cycles[i] = c
                            break
                    if new:
                        self._cycles.append([fact_node])
        return self._cycles

    @property
    def roots(self) -> list['TKBNode']:
        if self._roots is None:
            self._roots = [fact_node for fact_node in self.fact_nodes if not len(
                fact_node.parent_nodes)]
            for cycle in self.cycles:
                if (cycle[0].roots is None) or (not len(cycle[0].roots)):
                    append = True
                    for root in self._roots:
                        if root.has_as_child(cycle[0]):
                            append = False
                            break
                    if append:
                        self._roots.append(cycle[0])
        return self._roots

    @property
    def nodes_by_level(self) -> dict:
        res = {}
        level = 0
        nodes = [node for node in self.all_nodes if node.level == level]
        while len(nodes):
            res[level] = nodes
            level += 1
            nodes = [node for node in self.all_nodes if node.level == level]
        return res

    @property
    def max_width(self):
        return max([len(nodes) for nodes in self.nodes_by_level.values()])

    def get_node_postion(self, node: 'TKBNode') -> NodePositionDict:
        nodes = [n for n in self.all_nodes if n.level == node.level]
        return {
            'x': node.level * self.x_distance + (
                self.fact_x_delta if isinstance(
                    node, TFactNode) else self.rule_x_delta
            ),
            'y': (nodes.index(node) + (self.max_width - len(nodes) / 2 - 1)) * self.y_distance + (
                self.fact_y_delta if isinstance(
                    node, TFactNode) else self.rule_y_delta
            )
        }

    @property
    def all_facts(self) -> QuerySet[Fact]:
        return [fact_node.store for fact_node in self.fact_nodes]

    @property
    def all_rules(self) -> QuerySet[Rule]:
        return [rule_node.store for rule_node in self.rule_nodes]

    @property
    def all_conditions(self) -> QuerySet[ConditionComponent]:
        return ConditionComponent.objects.filter(condition__knowledge_base=self.kb)

    @property
    def all_conclusions(self) -> QuerySet[ConclusionComponent]:
        return ConclusionComponent.objects.filter(conclusion__knowledge_base=self.kb)

    @property
    def graph(self):
        return {
            'facts': GraphFactSerializer(self.all_facts, many=True).data,
            'rules': GraphRuleSerializer(self.all_rules, many=True).data,
            'conditions': GraphConditionSerializer(self.all_conditions, many=True).data,
            'conclusions': GraphConclusionSerializer(self.all_conclusions, many=True).data,
            'graph': {
                'nodes': [node.graph_node for node in self.all_nodes],
                'edges': [edge.graph_edge for edge in self.all_edges]
            },
            'cycles': [
                [node.id for node in cycle]
                for cycle in self.cycles
            ]
        }


class TKBNode:
    store: Fact | Rule = None  # type: Fact | Rule
    graph: "TKBGraph" = None  # type: TKBGraph
    input: list["TKBEdge"] = []    # type: list[TKBEdge]
    output: list["TKBEdge"] = []   # type: list[TKBEdge]
    _roots = False
    _level: int | None = None

    def __init__(self, store: Fact | Rule, graph: TKBGraph) -> None:
        self.store = store
        self.graph = graph
        self.input = []
        self.output = []
        self._roots = False
        self._level = None

    @property
    def object(self):
        return self.store.dto if self.store else None

    @property
    def id(self) -> int:
        return self.graph.all_nodes.index(self) + 1

    @property
    def parent_nodes(self) -> list['TKBNode']:
        return [edge.parent for edge in self.input]

    @property
    def child_nodes(self) -> list['TKBNode']:
        return [edge.child for edge in self.output]

    def has_as_parent(self, node: 'TKBNode', watched: list['TKBNode'] = []) -> bool:
        if node in self.parent_nodes:
            return True
        for parent in self.parent_nodes:
            if (parent not in watched) and (parent.has_as_parent(node, watched=watched + [parent])):
                return True
        return False

    def has_as_child(self, node: 'TKBNode', watched: list['TKBNode'] = []) -> bool:
        if node in self.child_nodes:
            return True
        for child in self.child_nodes:
            if (child not in watched) and (child.has_as_child(node, watched=watched + [child])):
                return True
        return False

    @property
    def roots(self) -> list['TKBNode']:
        if (not self._roots) and (self._roots is not None):
            if not len(self.parent_nodes):
                self._roots = [self]
                return self._roots
            ps = [p for p in self.parent_nodes if not p.has_as_parent(self)]
            self._roots = None
            if len(ps):
                roots = []
                for p in ps:
                    for r in p.roots:
                        if r not in roots:
                            roots.append(r)
                self._roots = roots
        return self._roots

    @staticmethod
    def get_level(node: 'TKBNode', next_child: 'TKBNode', level=0, watched: list['TKBNode'] = []) -> int:
        if node == next_child:
            return level
        cs = [c for c in next_child.child_nodes if (
            c.has_as_child(node) or c == node) and (c not in watched)]
        if len(cs):
            levels = [TKBNode.get_level(
                node, c, level + 1, watched=watched + [c]) for c in cs]
            levels = [lev for lev in levels if lev is not None]
            return min(levels) if levels else 0

    @property
    def level(self) -> int:
        if self._level is None:
            if not len(self.parent_nodes):
                self._level = 0
                return self.level
            ps = [p for p in self.parent_nodes if not p.has_as_child(p)]
            if len(ps):
                self._level = max([p.level for p in ps]) + 1
                return self.level
            roots = [r for r in self.graph.roots if r.has_as_child(
                self) or (r == self)]
            if len(roots):
                levels = [TKBNode.get_level(self, r) for r in roots]
                levels = [lev for lev in levels if lev is not None]
                self._level = min(levels)
        return self._level

    @property
    def type(self):
        return None

    @property
    def position(self):
        return self.graph.get_node_postion(self)

    @property
    def graph_node(self):
        return {
            'id': str(self.id),
            'type': self.type,
            'position': self.position,
            'draggable': False,
            'sourcePosition': "right",
            'targetPosition': "left",
            'data': self.data
        }

    @property
    def data(self):
        return None


class TFactNode(TKBNode):
    store = None  # type: Fact

    def __init__(self, fact: Fact, graph: TKBGraph) -> None:
        super().__init__(store=fact, graph=graph)

    @property
    def type(self):
        return 'fact'

    @property
    def data(self):
        return {
            'fact': self.store.id
        }


class TRuleNode(TKBNode):
    store = None  # type: Rule

    def __init__(self, rule: Rule, graph: TKBGraph) -> None:
        super().__init__(store=rule, graph=graph)

    @property
    def type(self):
        return 'rule'

    @property
    def data(self):
        return {
            'rule': self.store.id
        }


class TKBEdge:
    parent = None  # type: TKBNode
    child = None   # type: TKBNode

    def __init__(self, parent: TKBNode, child: TKBNode) -> None:
        if parent.store.id == 1:
            print('z')
        self.parent = parent
        self.child = child
        parent.output.append(self)
        child.input.append(self)

    @property
    def id(self):
        return f'e{self.parent.id}-{self.child.id}'

    @property
    def instance(self) -> ConditionComponent | ConclusionComponent:
        if isinstance(self.child, TRuleNode) and isinstance(self.parent, TFactNode):
            return ConditionComponent.objects.get(condition=self.child.store, fact=self.parent.store)
        if isinstance(self.parent, TRuleNode) and isinstance(self.child, TFactNode):
            return ConclusionComponent.objects.get(conclusion=self.parent.store, fact=self.child.store)
        return None

    @property
    def type(self):
        return 'condition' if isinstance(
            self.child, TRuleNode
        ) and isinstance(
            self.parent, TFactNode
        ) else 'conclusion'

    @property
    def graph_edge(self) -> dict:
        return {
            'id': self.id,
            'type': self.type,
            'data': {
                self.type: self.instance.id
            },
            'source': str(self.parent.id),
            'target': str(self.child.id)
        }
