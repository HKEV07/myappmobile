from django.urls import path 

from Facturations.Clients.views import (
    GetClientsAPIView,
    AddClientAPIView,
    GetClientByIdAPIView,
    UpdateClientAPIView,
    DeleteClientAPIView
)

urlpatterns = [
    path('get_clients/', GetClientsAPIView.as_view()),
    path("add/", AddClientAPIView.as_view(), name="add_client"),
    path('<int:client_id>/get_by_id/', GetClientByIdAPIView.as_view(), name='get_client_by_id'),  
    path('<int:client_id>/update/', UpdateClientAPIView.as_view(), name='update_client'),  
    path('<int:client_id>/delete/', DeleteClientAPIView.as_view(), name='delete_client'),
]


