from core.models.models_tables import EcrituresComptables

def lier_facture_a_mouvement(facture_id: int, mouvement_id: int):
    """
    Associe une facture à une écriture comptable en liant facture_id au mouvement (ORM).
    """

    # On récupère l'écriture liée au mouvement
    ecriture = EcrituresComptables.objects.filter(mouvement_id=mouvement_id).first()

    if not ecriture:
        print(f"⚠️ Aucune écriture comptable trouvée avec mouvement_id {mouvement_id}")
        return False

    # Mise à jour
    ecriture.facture_id = facture_id
    ecriture.save(update_fields=["facture_id"])

    print(f"✅ Écriture {ecriture.id} mise à jour : mouvement {mouvement_id} → facture {facture_id}")
    return True
