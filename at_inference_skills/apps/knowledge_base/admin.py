from django.contrib import admin

from at_inference_skills.apps.knowledge_base import models


@admin.register(models.KnowledgeBase)
class KnowledgeBaseAdmin(admin.ModelAdmin):
    list_display = ('name', 'user_id', 'username')
    search_fields = ('name', 'user_id', 'username')


@admin.register(models.Fact)
class FactAdmin(admin.ModelAdmin):
    list_display = ('name', 'knowledge_base')
    search_fields = ('name', 'knowledge_base__name')
    list_filter = ('knowledge_base',)


@admin.register(models.Rule)
class RuleAdmin(admin.ModelAdmin):
    list_display = ('number', 'knowledge_base')
    search_fields = ('number', 'knowledge_base__name')
    list_filter = ('knowledge_base',)


@admin.register(models.ConditionComponent)
class ConditionComponentAdmin(admin.ModelAdmin):
    list_display = ('rule', 'fact', 'ca', 'number')
    search_fields = ('fact__name',)
    list_filter = ('rule__knowledge_base', 'rule')


@admin.register(models.ConclusionComponent)
class ConclusionComponentAdmin(admin.ModelAdmin):
    list_display = ('rule', 'fact', 'ca')
    search_fields = ('fact__name',)
    list_filter = ('rule__knowledge_base', 'rule')
