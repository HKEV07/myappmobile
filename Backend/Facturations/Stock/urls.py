from django.urls import path
from Facturations.Stock.views.views import verify_stock_batch
from Facturations.Stock.views import (
    get_produits,
    get_produit,
    get_mouvements,
    update_produit,
    delete_produit,
    create_produit,
    create_mouvement,
    get_statistiques,
    get_alertes,
    get_all_mouvements,
    create_reservation,
    GetMouvementsByClientAPIView,
    get_mouvements_by_fournisseur,
    get_derniers_mouvements,
    get_stock_disponible,
    get_fournisseurs
)
urlpatterns = [
    path('get_produits/',get_produits ,name="get_produits"),
    path('get_produit/<int:id_stock>/',get_produit ,name="get_produit_by_id"),
    path('get_mouvements/<int:id_stock>/',get_mouvements ,name="get_mouvements"),
    path('update_produit/<int:id_stock>/',update_produit ,name="update_produit"),
    path('delete_produit/<int:id_stock>/',delete_produit ,name="delete_produit"),
    path('create_produit/',create_produit ,name="create_produit"),
    path('create_mouvement/',create_mouvement ,name="create_mouvement"),
    path('get_statistiques/',get_statistiques ,name="get_statistiques"),
    path('get_alertes/',get_alertes ,name="get_alertes"),
    path('get_all_mouvements/',get_all_mouvements ,name="get_all_mouvements"),
    path('create_reservation/',create_reservation ,name="create_reservation"),
    # path("get_mouvements_by_client/<str:client_name>/",GetMouvementsByClientAPIView.as_view()),
    path("mouvements/<str:fournisseur_name>/",get_mouvements_by_fournisseur,name="get_mouvements_by_fournisseur"),    
    path('get_derniers_mouvements/',get_derniers_mouvements ,name="get_derniers_mouvements"),
    path('get_stock_disponible/<int:id_stock>/',get_stock_disponible.get_stock_disponible_view ,name="get_stock_disponible"),
    path('get_fournisseurs/',get_fournisseurs ,name="get_fournisseurs"),
    path('verify_stock_disponible/',get_stock_disponible.verify_stock_disponible_view ,name="verify_stock_disponible"),
    path('get_mouvements_by_client/<str:client_id>/', GetMouvementsByClientAPIView.as_view(), name='get_mouvements_by_client'),
    path('verify_stock_batch/', verify_stock_batch, name='verify_stock_batch'),

      
]


