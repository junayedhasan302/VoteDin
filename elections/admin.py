from django.contrib import admin
from elections.models import Election, ElectionJudge, ElectionManager


@admin.register(Election)
class ElectionAdmin(admin.ModelAdmin):
    list_display = ('title', 'election_type', 'status', 'voting_method', 'start_time', 'end_time', 'results_published')
    list_filter = ('status', 'election_type', 'voting_method')
    search_fields = ('title', 'slug')


@admin.register(ElectionManager)
class ElectionManagerAdmin(admin.ModelAdmin):
    list_display = ('election', 'user', 'assigned_by', 'assigned_at')


@admin.register(ElectionJudge)
class ElectionJudgeAdmin(admin.ModelAdmin):
    list_display = ('election', 'user', 'assigned_by', 'assigned_at')
