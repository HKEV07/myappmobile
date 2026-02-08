"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.urls import path, include
from django.contrib import admin
from django.urls import path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('Achats/', include('Achats.urls')),
    path('api/', include('Auth.urls')),
    path('api/', include('Utilisateurs.urls')),
    path('api/', include('Entreprises.urls')),  
    path('api/plan_comptable/', include('PlanComptable.urls')),
    path('api/dashboard/',include('Dashboard.urls')),
    path('api/Categorisation/',include('Categorisation.urls')) ,
    path('api/', include('Immobilisations.urls')),
    path('Ventes/', include('Ventes.urls')),
    path('api/', include('Relives_bancaires.urls')),
    path('api/Banque/', include('Banque.urls')),  # ✅ Module Banque restauré
    path('api/Tva/', include('Tva_operations.urls')),
    path("api/revision/", include("Revision.urls")),
    path("saisie_comptable/", include("Saisie_Comptable.urls")),
    path('Facturations/', include("Facturations.urls")),
    path('prestations/', include("Prestations.urls")),
    
    path('api/azure-whatsapp/', include('whatsapp.urls')),
    path('whatsapp/', include('whatsapp.urls')),
    path('api/cabinet/', include('cabinet.urls')),
    path('api/cabinet/test/', include('cabinet.urls')),

    # path('api/', include('Tva_operations.urls')),
]
