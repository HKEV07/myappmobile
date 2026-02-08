from django.urls import path
from .views import (
    create_category,
    create_group,
    delete_category,
    delete_group,
    get_categories_by_group,
    get_comptes_principales,
    get_groups,
    update_category,
    get_categories_grouped
)

urlpatterns = [
    path('create_category/', create_category, name='create_category'),
    path('create_group/', create_group, name='create_group'),
    path('delete_categorie/<int:id_categorie_groupe>', delete_category, name='delete_categorie'),
    path('delete_group/', delete_group, name='delete_group'),
    path('get_groupes/', get_groups, name='get_groupes'),
    path('get_categorie/', get_categories_by_group, name='get_categorie'),
    path('get_comptes_principales/', get_comptes_principales, name='get_comptes_principales'),
    path('update_categorie/<int:id_categorie_groupe>', update_category, name='update_categorie'),
    path('categories_grouped/', get_categories_grouped, name='get_categories_grouped'),
]
