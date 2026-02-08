from django.urls import path
from Dashboard.views import chiffre_affaires , repartition_charges

# from django.urls import path
from .views.dashboard_views import (
    get_ventes_dashboard,
    get_achats_dashboard,
    get_flux_tresorerie,
    get_solde_initial
)


urlpatterns = [
    path('chiffre_affaires/',chiffre_affaires),
    path('repartition_charges/',repartition_charges),

    # api/dashboard/
    path('ventes/', get_ventes_dashboard, name='dashboard-ventes'),
    path('achats/', get_achats_dashboard, name='dashboard-achats'),
    path('flux-tresorerie/', get_flux_tresorerie, name='dashboard-flux'),
    path('solde-initial/', get_solde_initial, name='dashboard-solde-initial'),
    # /api/dashboard/achats/
]