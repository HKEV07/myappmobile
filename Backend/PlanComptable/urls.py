from django.urls import path
from PlanComptable.views import list_plan_comptable,save_plan_comptable ,clear_plan_comptable
urlpatterns = [
    path('list/', list_plan_comptable, name='list_plan_comptable'),
    path('save/', save_plan_comptable, name='save_plan_comptable'),
    path('clear/', clear_plan_comptable, name='clear_plan_comptable'),
]