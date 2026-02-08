from Utilisateurs.profile_view import profile
from django.urls import path

from Utilisateurs.views import (
    register,
    change_password,
    assign_role,
    get_role,
    validate_email,
    check_email,  # Now implemented
    check_email_code,
    check_company_name,
    get_users_by_entreprise,
    add_user,
    getUserEntrepriseInfo,
    request_password_reset,
    confirm_password_reset,
    validate_activation_token  # 🔥 Nouveau endpoint
)
from Utilisateurs.views.list_entreprises_view import list_entreprises
from Utilisateurs.csrf_view import csrf_token
from Utilisateurs.views.email_verification_view import (
    verify_email_code,
    resend_verification_code,
    get_verification_status
)

urlpatterns = [
    path('register/', register, name='register'),
    path('check_email/', check_email, name='check_email'),
    path('check_company_name/', check_company_name, name='check_company_name'),
    path('change_password/', change_password, name='change_password'),
    path('assign_role/', assign_role, name='assign_role'),
    path('get_role/', get_role, name='get_role'),
    path('validate_email/', validate_email, name='validate_email'),
    path('check_email_code/', check_email_code, name='check_email_code'),
    path('get_users_by_entreprise/', get_users_by_entreprise, name='get_users_by_entreprise'),
    path('list_entreprises/', list_entreprises, name='list_entreprises'),
    path('add_user/', add_user, name='add_user'),
    path('user-entreprise-info/', getUserEntrepriseInfo, name='user-entreprise-info'),
    # Endpoints pour la vérification d'email
    path('verify-email-code/', verify_email_code, name='verify_email_code'),
    path('resend-verification-code/', resend_verification_code, name='resend_verification_code'),
    path('verification-status/', get_verification_status, name='get_verification_status'),
    # 🔥 Endpoint pour validation du token d'activation cabinet
    path('validate-activation-token/', validate_activation_token, name='validate_activation_token'),
    path('csrf/', csrf_token, name='csrf_token'),
    path('profile/', profile, name='profile'),
    path('request_password_reset/', request_password_reset, name='request_password_reset'),
    path('confirm_password_reset/', confirm_password_reset, name='confirm_password_reset'),
]