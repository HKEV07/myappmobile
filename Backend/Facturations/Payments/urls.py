from django.urls import path

from Facturations.Payments.views import (
    CreatePaiementPlanifieAPIView,
    CreatePaiementEffectueAPIView,
    GetPaiementsDevisAPIView,
    MarquerPaiementEffectueAPIView,
    DeletePaiementAPIView,
    MarquerChequeEffectueAPIView,
    get_cheques_traites,
    CreatePaiementPlanifieFacture,
    CreatePaiementEffectueFacture,
    GetPaiementsFacture,
    MarquerChequeEffectueFacture,
    DebugPaiementsFacture,
    
)
from .views.update_encaisse_devis import UpdateEncaisseDevisAPIView


urlpatterns = [
    path('planifie/create/',CreatePaiementPlanifieAPIView.as_view()),
    path("effectues/create/", CreatePaiementEffectueAPIView.as_view()),
    
    path('planifie_fc/create/',CreatePaiementPlanifieFacture.as_view()),    
    path("effectues_fc/create/", CreatePaiementEffectueFacture.as_view()),
    
    path('get_payments_devis/<int:devis_id>/',GetPaiementsDevisAPIView.as_view()),
    path('get_payments_facture/<str:facture_numero>/',GetPaiementsFacture.as_view()),  
      
    path("planifies/<int:paiement_id>/effectuer/", MarquerPaiementEffectueAPIView.as_view()),
    path('paiements/delete/<int:paiement_id>/<str:type_paiement>/',DeletePaiementAPIView.as_view(),name='delete_paiement'),
    path("planifie/<int:paiement_id>/cheque/<int:cheque_index>/effectuer/",MarquerChequeEffectueAPIView.as_view(),name="marquer_cheque_effectue"),
    path('Devis/<int:devis_id>/update_encaisse/', UpdateEncaisseDevisAPIView.as_view(), name='update_encaisse_devis'),

    path("get_cheques_traites/",get_cheques_traites,name="get_cheques_traites") ,
    
    path("planifie_fc/<int:paiement_id>/cheque/<int:cheque_index>/effectuer/",MarquerChequeEffectueFacture.as_view(),name="marquer_cheque_effectue_facture"),
    
    path('debug_payments_facture/<str:facture_numero>/',DebugPaiementsFacture.as_view()),      
]


