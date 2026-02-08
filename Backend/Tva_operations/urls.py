from django.urls import path

from rest_framework.routers import DefaultRouter

from Tva_operations.views import (
    GetDeclarations,
    get_tva,
    create_declaration,
    update_declaration,
    set_tva_doc,
    generer_formulaire,
    delete_all_declarations,
    get_all_tva_declarations,
    delete_declaration,
)

router = DefaultRouter()
router.register(r'get_declarations', GetDeclarations, basename='get_declarations')

urlpatterns = [
    path('get_tva/', get_tva, name='get_tva'),
    path('create_declaration/', create_declaration, name='create_declaration'),
    path('update_declaration/<int:pk>/', update_declaration, name='update_declaration'),
    path('valider_declaration/', set_tva_doc, name='valider_declaration'),
    path('generer-formulaire/', generer_formulaire, name='generer-formulaire'),
    path('delete_all_declarations/', delete_all_declarations, name='delete_all_declarations'),
    path('get_all_tva_declarations/', get_all_tva_declarations, name='get_all_tva_declarations'),
    path('delete_declaration/<int:declaration_id>/', delete_declaration, name='delete_declaration'),
]

urlpatterns += router.urls
