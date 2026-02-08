from django.urls import path, include
from Facturations.views.template_views import (
    ListCreateTemplatesView,
    TemplateDetailView,
    GetDefaultTemplateView,
)


urlpatterns = [
    path('Devis/', include('Facturations.Devis.urls')),
    path('Clients/', include('Facturations.Clients.urls')),
    path('Payments/', include('Facturations.Payments.urls')),
    path('Fournisseurs/', include('Facturations.Fournisseurs.urls')),
    path('Factures/', include('Facturations.Factures.urls')),
    path('Stock/', include('Facturations.Stock.urls')),
    
    # Routes pour les templates
    path('Templates/<int:entreprise_id>/', ListCreateTemplatesView.as_view(), name='list-create-templates'),
    path('Templates/detail/<int:template_id>/', TemplateDetailView.as_view(), name='template-detail'),
    path('Templates/default/<int:entreprise_id>/', GetDefaultTemplateView.as_view(), name='get-default-template'),
]


