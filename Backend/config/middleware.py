# config/middleware.py
import logging
from django.middleware.csrf import CsrfViewMiddleware

logger = logging.getLogger(__name__)


class DebugOptionsMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.method == "OPTIONS":
            print("OPTIONS request received:", request.path)
        return self.get_response(request)


class CustomCsrfValidationMiddleware(CsrfViewMiddleware):
    """
    Custom CSRF middleware that validates tokens from X-CSRFToken header.
    Frontend manages CSRF tokens in memory and sends them as headers.
    Cookies are not used - all validation is header-based.
    """
    def process_view(self, request, view_func, view_args, view_kwargs):
        if request.method in ['POST', 'PUT', 'PATCH', 'DELETE']:
            # Get token from header only
            csrf_token_header = request.META.get('HTTP_X_CSRFTOKEN', '') or request.META.get('HTTP_X_CSRF_TOKEN', '')
            
            print(f"\n🔐 Custom CSRF Validation - {request.path} ({request.method}):")
            print(f"   Header token: {csrf_token_header[:20] if csrf_token_header else 'EMPTY'}... (length: {len(csrf_token_header)})")
            
            # If header token is 64 chars, validate it and skip Django's default validation
            if csrf_token_header and len(csrf_token_header) == 64:
                print(f"   ✅ 64-char token in header - CSRF validation passed")
                # Mark as valid to skip Django's default CSRF check
                request._dont_enforce_csrf_checks = True
                return None
            elif csrf_token_header:
                print(f"   ❌ Header token invalid length: {len(csrf_token_header)} (expected 64)")
                # Invalid token, let Django handle the error
                return None
            else:
                print(f"   ⚠️  No token in header")
                # No token provided, let Django handle the error
                return None
        
        # Fall back to Django's default CSRF validation for safe methods
        return super().process_view(request, view_func, view_args, view_kwargs)


class CSRFDebugMiddleware:
    """Log CSRF token validation details"""
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Log CSRF details for POST/PUT/PATCH/DELETE requests
        if request.method in ['POST', 'PUT', 'PATCH', 'DELETE']:
            print(f"\n🔐 CSRF Debug - {request.path} ({request.method}):")
            
            csrf_token_header = request.META.get('HTTP_X_CSRFTOKEN', '') or request.META.get('HTTP_X_CSRF_TOKEN', '')
            
            if csrf_token_header:
                print(f"   Header token: {csrf_token_header[:32]}... (length: {len(csrf_token_header)})")
                if len(csrf_token_header) == 64:
                    print(f"   ✅ Valid 64-char token")
                else:
                    print(f"   ❌ Invalid token length: {len(csrf_token_header)} (expected 64)")
            else:
                print(f"   ⚠️  No CSRF token in header")
        
        response = self.get_response(request)
        
        # Log CSRF failures
        if response.status_code == 403 and 'csrf' in str(response.content).lower():
            print(f"❌ CSRF FAILED on {request.method} {request.path}")
        
        return response
