from django.db import transaction
from core.models.models_tables import MouvementsBancaires

def valider_mouvement_bancaire(mouvement_bancaire_id: int):
    try:
        mouvement = MouvementsBancaires.objects.filter(id=mouvement_bancaire_id).first()
        if not mouvement:
            print(f"⚠️ Mouvement bancaire {mouvement_bancaire_id} introuvable")
            return

        with transaction.atomic():
            mouvement.statut_validation = "valide"
            mouvement.statut_rapprochement = "Valide"
            mouvement.save()

        print(f"✅ Mouvement bancaire {mouvement_bancaire_id} validé avec succès")
    except Exception as e:
        print("⚠️ Erreur :", e)
