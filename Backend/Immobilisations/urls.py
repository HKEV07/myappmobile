from django.urls import path
from .views import get_amortissement ,generer_ecritures_annuelles ,list_immobilisations ,immobilisations_valides,update_immobilisation
urlpatterns = [
    path('amortissement/<int:immobilisation_id>/', get_amortissement, name='get_amortissement'),
    path('generer_ecritures_annuelles/', generer_ecritures_annuelles, name='generer_ecritures_annuelles'),
    path('list_immobilisations/', list_immobilisations, name='list_immobilisations'),
    path('immobilisations_valides/', immobilisations_valides, name='immobilisations_valides'),
    path('update_immobilisation/<int:immobilisation_id>/', update_immobilisation, name='update_immobilisation'),
    
]
