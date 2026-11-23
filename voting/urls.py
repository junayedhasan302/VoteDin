from django.urls import path
from voting import views

app_name = 'voting'

urlpatterns = [
    path('', views.voter_dashboard_view, name='voter_dashboard'),
    path('elections/', views.voter_available_elections_view, name='voter_available_elections'),
    path('upcoming/', views.voter_upcoming_elections_view, name='voter_upcoming_elections'),
    path('elections/<slug:slug>/', views.voter_election_detail_view, name='voter_election_detail'),
    path('elections/<slug:slug>/vote/', views.voter_cast_vote_view, name='voter_cast_vote'),
    path('participation/', views.voter_participation_view, name='voter_participation'),
    path('profile/', views.voter_profile_view, name='voter_profile'),
]
