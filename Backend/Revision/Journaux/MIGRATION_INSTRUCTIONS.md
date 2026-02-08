# Script pour créer la migration Django pour le nouveau modèle JournalComptesDefaut

"""
Exécutez ceci dans le terminal:

cd /Users/yousseflasfar/TECH/Claris_V2/Backend

# Créer les migrations
python manage.py makemigrations Revision

# Appliquer les migrations
python manage.py migrate

# Vérifier la table a été créée:
python manage.py sqlmigrate Revision 0002

# Tester avec le shell Django:
python manage.py shell

from Revision.Journaux.models import JournalComptesDefaut
from core.models.models_tables import JournauxComptables, PlanComptable, Entreprises

# Créer une config de test
journal = JournauxComptables.objects.first()
compte_debit = PlanComptable.objects.filter(compte_principal='512').first()
compte_credit = PlanComptable.objects.filter(compte_principal='401').first()
entreprise = Entreprises.objects.first()

config = JournalComptesDefaut.objects.create(
    id_journal=journal,
    compte_debit=compte_debit,
    compte_credit=compte_credit,
    entreprise=entreprise
)

print(config.to_dict())
"""
