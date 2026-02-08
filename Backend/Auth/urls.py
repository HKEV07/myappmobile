from django.urls import path
from Auth.views import (
    refresh_view ,
    whoami_view ,
    login_view ,
    get_csrf_token ,
    profile_view,
    logout_view,
    csrf_diagnostic
    
    )
urlpatterns = [
    path("login/", login_view),
    path("refresh/", refresh_view),
    path("whoami/", whoami_view),
    path("logout/", logout_view),
    path("csrf/", get_csrf_token),
    path("csrf-diagnostic/", csrf_diagnostic),
    path("profile/", profile_view),  
]
