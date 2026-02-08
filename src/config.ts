// API Configuration
// For Android Emulator: use 10.0.2.2 (special alias for host machine) or your machine's IP
// For iOS Simulator: use 127.0.0.1 or your machine's IP
// For physical device: use your machine's IP (e.g., 192.168.x.x)
export const API_BASE_URL = 'http://10.0.2.2:8000'; 
// export const API_BASE_URL = 'http://192.168.1.100:8000'; // Physical device - replace with your IP
// export const API_BASE_URL = 'http://localhost:8000'; // iOS Simulator

export const API_ENDPOINTS = {
  LOGIN: '/api/login/',
  REGISTER: '/api/register/',
  LOGOUT: '/api/logout/',
  CSRF: '/api/csrf/',
  CHECK_EMAIL: '/api/check_email/',
  VALIDATE_EMAIL: '/api/validate_email/',
  VERIFY_EMAIL_CODE: '/api/verify-email-code/',
  SEND_EMAIL_CODE: '/api/resend-verification-code/',
  CHECK_COMPANY_NAME: '/api/check_company_name/',
  RESET_PASSWORD: '/api/request_password_reset/',
  CONFIRM_PASSWORD_RESET: '/api/confirm_password_reset/',
  
  // Dashboard endpoints
  DASHBOARD_VENTES: '/api/dashboard/ventes/',
  DASHBOARD_ACHATS: '/api/dashboard/achats/',
  DASHBOARD_FLUX_TRESORERIE: '/api/dashboard/flux-tresorerie/',
  DASHBOARD_SOLDE_INITIAL: '/api/dashboard/solde-initial/',
};
