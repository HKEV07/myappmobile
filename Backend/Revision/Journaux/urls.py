from django.urls import path
from .views.get_journaux import get_journaux
from .views.add_journaux import add_journal
from .views.manage_journal import manage_journal
from .views.list_journaux import list_journaux
from .views.get_ecritures import get_ecritures_view
from .views.add_ecriture import add_ecriture_view
from .views.update_ecriture import update_ecriture_view
from .views.comptes_defaut_view import comptes_defaut_view, reinitialize_ecritures_view, get_task_status_view

urlpatterns = [
    path("", list_journaux, name="list_journaux"),  # GET liste tous les journaux
    path("get/", get_journaux, name="get_journaux"),
    path("add/", add_journal, name="add_journal"),
    path("<int:journal_id>/", manage_journal, name="manage_journal"),  # GET, PUT, DELETE
    path("ecritures/", get_ecritures_view, name="get_ecritures"),
    path("ecritures/add/", add_ecriture_view, name="add_ecriture"),
    path("update/", update_ecriture_view, name="update_ecriture"),
    # ✅ Une seule route pour GET, POST, DELETE sur comptes-defaut
    path("comptes-defaut/", comptes_defaut_view, name="comptes_defaut"),
    # Route pour réinitialiser les écritures avec les comptes par défaut
    path("reinitialize-ecritures/", reinitialize_ecritures_view, name="reinitialize_ecritures"),
    # Route pour consulter l'état d'une tâche Celery
    path("task-status/", get_task_status_view, name="get_task_status"),
]
