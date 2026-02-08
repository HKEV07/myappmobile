from django.urls import path 

from Facturations.Fournisseurs.views import (
    GetFournisseursAPIView,
    CreateFournisseurAPIView,
    GetFournisseurAPIView,
    UpdateFournisseurAPIView,
    DeleteFournisseurAPIView,
    FournisseursStatsAPIView,
    FournisseursCategoriesAPIView
)

urlpatterns = [
    path('get_fournisseurs/', GetFournisseursAPIView.as_view()),
    path("create/", CreateFournisseurAPIView.as_view()),
    path('<int:fournisseur_id>/get_by_id/', GetFournisseurAPIView.as_view()),  
    path('<int:fournisseur_id>/update/', UpdateFournisseurAPIView.as_view()),  
    path('<int:fournisseur_id>/delete/', DeleteFournisseurAPIView.as_view()),
    path('stats/', FournisseursStatsAPIView.as_view(), name='fournisseurs_stats'),
    path('categories/', FournisseursCategoriesAPIView.as_view(), name='fournisseurs_categories'),    
]


