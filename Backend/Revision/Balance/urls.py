from django.urls import path
from .views.get_balance_comptable import balance_comptable
urlpatterns = [
    path("get/", balance_comptable, name="get_balance_comptable"),
]