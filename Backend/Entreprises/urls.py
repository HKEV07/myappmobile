from django.urls import path
from Entreprises.views import (
    get_current_user_entreprise,
    get_entreprise_info,
    update_entreprise_info,
    get_entreprise_details,
    get_entreprises,
    switch_entreprise,
    DeleteEntrepriseLogo,
    GetEntrepriseLogo,
    UploadEntrepriseLogo
)
from Entreprises.views_comptables import search_comptables, mandater_comptable, get_comptable_info_view, list_mandates, accept_mandate, list_pending_mandates, check_active_mandate, cancel_mandate, list_all_mandates, get_mandate_status, cabinet_cancel_mandate
from Entreprises.views_devis_client import get_devis_for_client, accepter_devis_client, refuser_devis_client
from Entreprises.views_devis_client_check import get_devis_in_progress
from Entreprises.debug_views import debug_current_user

urlpatterns = [
    path('current-user-entreprise/', get_current_user_entreprise, name='get_current_user_entreprise'),
    path('entreprise_info/<int:entreprise_id>/', get_entreprise_info, name='get_entreprise_info'),
    path('entreprise/<int:entreprise_id>/update/', update_entreprise_info, name='update_entreprise_info'),
    path('entreprise/<int:entreprise_id>/details/', get_entreprise_details, name='get_entreprise_details'),
    path('entreprises/', get_entreprises, name='get_entreprises'),
    path('entreprises/switch/<int:entreprise_id>/', switch_entreprise, name='switch_entreprise'),
    path('<int:entreprise_id>/delete_logo/', DeleteEntrepriseLogo.as_view(), name='delete_entreprise_logo'),
    path('<int:entreprise_id>/get_logo/', GetEntrepriseLogo.as_view(), name='get_entreprise_logo'),
    path('<int:entreprise_id>/upload_logo/', UploadEntrepriseLogo.as_view(), name='upload_entreprise_logo'),
    
    # API Comptables
    path('search-comptables/', search_comptables, name='search_comptables'),
    path('mandater-comptable/', mandater_comptable, name='mandater_comptable'),
    path('get-comptable-info/', get_comptable_info_view, name='get_comptable_info'),
    path('list-mandates/', list_mandates, name='list_mandates'),
    path('list-pending-mandates/', list_pending_mandates, name='list_pending_mandates'),
    path('list-all-mandates/', list_all_mandates, name='list_all_mandates'),
    path('get-mandate-status/', get_mandate_status, name='get_mandate_status'),
    path('accept-mandate/', accept_mandate, name='accept_mandate'),
    path('check-active-mandate/', check_active_mandate, name='check_active_mandate'),
    path('cancel-mandate/', cancel_mandate, name='cancel_mandate'),
    path('cabinet-cancel-mandate/', cabinet_cancel_mandate, name='cabinet_cancel_mandate'),
    
    # API Devis Client
    path('mes-devis/', get_devis_for_client, name='mes_devis'),
    path('mes-devis/<int:devis_id>/accepter/', accepter_devis_client, name='accepter_devis_client'),
    path('mes-devis/<int:devis_id>/refuser/', refuser_devis_client, name='refuser_devis_client'),
    path('devis-in-progress/', get_devis_in_progress, name='devis_in_progress'),
    
    # Debug
    path('debug-current-user/', debug_current_user, name='debug_current_user'),
]