from django.contrib import admin
from candidates.models import Candidate


@admin.register(Candidate)
class CandidateAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'symbol', 'election', 'affiliation', 'approval_status')
    list_filter = ('approval_status', 'election')
    search_fields = ('full_name', 'symbol', 'affiliation')
