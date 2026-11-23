from django.contrib import admin
from voting.models import BallotParticipation


# Only participation (who voted, without any candidate selection) is registered.
# AnonymousVote and AnonymousVoteSelection are intentionally NOT registered in Django Admin.
@admin.register(BallotParticipation)
class BallotParticipationAdmin(admin.ModelAdmin):
    list_display = ('election', 'voter', 'voted_at', 'receipt_code')
    list_filter = ('election',)
    readonly_fields = ('election', 'voter', 'voted_at', 'receipt_code')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
