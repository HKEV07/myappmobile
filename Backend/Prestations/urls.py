from django.urls import path
from Prestations.views import demandes_prestations, demande_prestation_detail, commentaires_prestation, delete_commentaire, marquer_commentaires_comme_lus, count_unread_comments

urlpatterns = [
    path('demandes/', demandes_prestations, name='demandes_prestations'),
    path('demandes/<int:demande_id>/', demande_prestation_detail, name='demande_prestation_detail'),
    path('demandes/<int:demande_id>/commentaires/', commentaires_prestation, name='commentaires_prestation'),
    path('demandes/<int:demande_id>/marquer-lus/', marquer_commentaires_comme_lus, name='marquer_commentaires_comme_lus'),
    path('commentaires/<int:commentaire_id>/delete/', delete_commentaire, name='delete_commentaire'),
    path('commentaires/unread-count/', count_unread_comments, name='count_unread_comments'),
]