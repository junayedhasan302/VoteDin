from django.urls import path
from eligibility import views

app_name = 'eligibility'

urlpatterns = [
    path('', views.eligibility_overview_view, name='eligibility_overview'),
    path('<int:election_pk>/', views.eligibility_edit_view, name='eligibility_edit'),
]
