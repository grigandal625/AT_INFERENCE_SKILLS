from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

from at_inference_skills.apps.knowledge_base.inference.classes import TConclusion
from at_inference_skills.apps.knowledge_base.inference.classes import TConclusionSet
from at_inference_skills.apps.knowledge_base.inference.classes import TCondition
from at_inference_skills.apps.knowledge_base.inference.classes import TConditionSet
from at_inference_skills.apps.knowledge_base.inference.classes import TFact
from at_inference_skills.apps.knowledge_base.inference.classes import TKnowledgeBase
from at_inference_skills.apps.knowledge_base.inference.classes import TRule


class KnowledgeBase(models.Model):  # Создание в БД таблицы "БЗ"
    name = models.CharField(max_length=50, verbose_name='название')
    user_id = models.CharField(
        max_length=255, verbose_name='идентификатор пользователя', editable=False)
    username = models.CharField(max_length=255, verbose_name='имя пользователя',
                                editable=False, null=True, blank=True, default=None)

    def __str__(self):
        return f'{self.pk}: {self.name} (id пользователя {self.user_id})'

    @property
    def dto(self):
        return TKnowledgeBase(rules=[r.dto for r in Rule.objects.filter(knowledge_base=self)])

    class Meta:
        verbose_name = 'база знаний'
        verbose_name_plural = 'базы знаний'


class Fact(models.Model):  # Создание в БД таблицы "Факт"
    name = models.CharField(max_length=70, verbose_name='название')
    knowledge_base = models.ForeignKey(
        KnowledgeBase, on_delete=models.CASCADE, verbose_name='база знаний')

    def save(self, *args, **kwargs):
        if not self.user_id:
            rules = Rule.objects.filter(Q(condition=self) | Q(conclusion=self))
            if rules.count():
                self.user_id = rules[0].knowledge_base.user_id
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.id}: {self.name}'

    @property
    def dto(self):
        return TFact(self.name)

    class Meta:
        verbose_name = 'факт'
        verbose_name_plural = 'факты'
        unique_together = ('name', 'knowledge_base')


class Rule(models.Model):  # Создание в БД таблицы "Правило"
    number = models.PositiveSmallIntegerField(verbose_name='номер правила')
    knowledge_base = models.ForeignKey(
        KnowledgeBase, on_delete=models.CASCADE, verbose_name='база знаний')
    condition = models.ManyToManyField(Fact, through='ConditionComponent', through_fields=(
        'rule', 'fact'), related_name='depended_rules', verbose_name='условие')
    conclusion = models.ManyToManyField(Fact, through='ConclusionComponent', through_fields=(
        'rule', 'fact'), related_name='inferred_by_rules', verbose_name='заключение')
    ca = models.FloatField(default=0.5, verbose_name='коэффициент ослабления')

    def save(self, *args, **kwargs):
        if not self.pk:
            number = 1
            rules = Rule.objects.filter(knowledge_base=self.knowledge_base)
            while rules.filter(number=number).count():
                number += 1
            self.number = number
        super().save()

    def __str__(self):
        return f'{self.id}: ({self.knowledge_base}) - {self.number}'

    @property
    def dto(self):
        condition = TConditionSet(
            *[p.dto for p in ConditionComponent.objects.filter(condition=self)])
        conclusion = TConclusionSet(
            *[c.dto for c in ConclusionComponent.objects.filter(conclusion=self)])
        return TRule(self.number, condition, conclusion, self.ca)

    class Meta:
        verbose_name = 'правило'
        verbose_name_plural = 'правила'
        unique_together = ('number', 'knowledge_base')


# Вспомогательная таблица при связи многие-ко-многим (правило - факт-посылка)
class ConditionComponent(models.Model):
    rule = models.ForeignKey(
        Rule, on_delete=models.CASCADE, verbose_name='правило', related_name='condition_components')
    fact = models.ForeignKey(
        Fact, on_delete=models.CASCADE, verbose_name='факт', related_name='condition_components')
    ca = models.FloatField(default=0.5, verbose_name='коэффициент ослабления')
    number = models.IntegerField(verbose_name='номер условия')

    @property
    def dto(self):
        return TCondition(name=self.fact.name, ca=self.ca, number=self.number)

    class Meta:
        verbose_name = 'компонент условия'
        verbose_name_plural = 'компоненты условий'

    def clean(self):
        if self.rule.knowledge_base.pk != self.fact.knowledge_base.pk:
            raise ValidationError(
                "Rule and Fact must belong to the same KnowledgeBase"
            )


# Вспомогательная таблица при связи многие-ко-многим (правило - факт-заключение)
class ConclusionComponent(models.Model):
    rule = models.ForeignKey(
        Rule, on_delete=models.CASCADE, verbose_name='правило', related_name='conclusion_components')
    fact = models.ForeignKey(
        Fact, on_delete=models.CASCADE, verbose_name='факт', related_name='conclusion_components')
    ca = models.FloatField(default=0.5, verbose_name='коэффициент ослабления')

    @property
    def dto(self):
        return TConclusion(name=self.fact.name, ca=self.ca)

    class Meta:
        verbose_name = 'компонент заключения'
        verbose_name_plural = 'компоненты заключений'

    def clean(self):
        if self.rule.knowledge_base.pk != self.fact.knowledge_base.pk:
            raise ValidationError(
                "Rule and Fact must belong to the same KnowledgeBase"
            )
