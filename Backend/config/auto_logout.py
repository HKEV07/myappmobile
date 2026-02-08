from django.utils import timezone
from django.http import JsonResponse
from django.contrib.auth import logout
import os


class AutoLogoutMiddleware:
    """Middleware to auto-logout users after a period of inactivity.

    Behavior:
    - If user is authenticated and the time since last activity exceeds
      AUTO_LOGOUT_TIMEOUT (seconds), the middleware logs out the user,
      clears auth cookies and returns a 401 JSON response with
      {'detail': 'session_expired'}.
    - Otherwise updates 'last_activity' in the session on each request.

    Configure timeout with the environment variable AUTO_LOGOUT_TIMEOUT
    (defaults to 1800 seconds = 30 minutes).
    """

    def __init__(self, get_response):
        self.get_response = get_response
        try:
            self.timeout = int(os.getenv("AUTO_LOGOUT_TIMEOUT", "1800"))
        except (TypeError, ValueError):
            self.timeout = 1800
        print(f"🔒 Auto-logout timeout set to: {self.timeout} seconds ({self.timeout/60} minutes)")

    def __call__(self, request):
        # Only consider authenticated users using session authentication
        user = getattr(request, "user", None)

        if user and user.is_authenticated:
            last_activity = request.session.get("last_activity")
            now_ts = timezone.now().timestamp()

            if last_activity is not None:
                try:
                    elapsed = now_ts - float(last_activity)
                except Exception:
                    elapsed = 0

                if elapsed > self.timeout:
                    # Invalidate session and tokens
                    logout(request)
                    response = JsonResponse({"detail": "session_expired"}, status=401)
                    # Remove common auth cookies used by this project
                    response.delete_cookie("access_token")
                    response.delete_cookie("refresh_token")
                    response.delete_cookie("sessionid")
                    return response

            # Update last activity timestamp on any authenticated request
            request.session["last_activity"] = now_ts
            request.session.modified = True

        return self.get_response(request)
