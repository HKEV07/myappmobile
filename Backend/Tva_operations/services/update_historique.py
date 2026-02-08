from Tva_operations.models import HistoriqueDeclarations

def update_historique(record_id: int, action: str, commentaire: str):
    """Update an existing historique record using Django ORM."""
    try:
        record = HistoriqueDeclarations.objects.get(id=record_id)
        record.action = action
        record.commentaire = commentaire
        record.save()
        print(f"✅ Ligne {record_id} mise à jour avec succès")
    except HistoriqueDeclarations.DoesNotExist:
        print(f"❌ Erreur : Ligne {record_id} introuvable")
    except Exception as e:
        print("❌ Erreur :", e)