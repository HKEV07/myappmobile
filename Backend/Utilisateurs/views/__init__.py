from .register_view import register, check_email, check_company_name
from .change_password_view import change_password
from .roles_view import assign_role, get_role
from .email_validation_view import validate_email, check_email_code
from .get_users_by_entreprise_view import get_users_by_entreprise
from .add_user_view import add_user
from .get_users_entreprises_infos import getUserEntrepriseInfo
from .password_reset_views import request_password_reset, confirm_password_reset
from .token_activation_view import validate_activation_token  # 🔥 Nouveau