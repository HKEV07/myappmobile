from django.db import transaction
from core.models.models_tables import (
   
    PaiementsFactures,
    MouvementsBancaires,
    Factures,
    DocumentsImportes,
    EcrituresComptables,
    LignesEcritures,
)
from Tva_operations.models import TvaOperations
import json


def supprimer_tva_operation(facture_id: int, societe_id: int) -> bool:
    """Supprime la ligne TVA liée à une facture et une société."""
    try:
        deleted, _ = TvaOperations.objects.filter(
            facture_id=facture_id, societe_id=societe_id
        ).delete()
        if deleted:
            print(f"✅ Ligne supprimée dans tva_operations (facture_id={facture_id}, societe_id={societe_id})")
        return deleted > 0
    except Exception as e:
        print("❌ Erreur lors de la suppression dans tva_operations :", e)
        return False


def delete_paiement_facture(paiement_id: int):
    """Supprime un paiement et retourne (facture_id, mouvement_bancaire_id)."""
    facture_id, mouvement_bancaire_id = None, None
    try:
        paiement = PaiementsFactures.objects.filter(id=paiement_id).first()
        if paiement:
            facture_id = paiement.facture_id
            mouvement_bancaire_id = paiement.mouvement_bancaire_id
            paiement.delete()
    except Exception as e:
        print("⚠️ Erreur dans delete_paiement_facture :", e)

    return facture_id, mouvement_bancaire_id


def valider_mouvement_bancaire(mouvement_bancaire_id: int):
    """Met à jour le statut d’un mouvement bancaire en 'valide'."""
    try:
        MouvementsBancaires.objects.filter(id=mouvement_bancaire_id).update(
            statut_validation="valide",
            statut_rapprochement="Valide",
        )
        print(f"✅ Mouvement bancaire {mouvement_bancaire_id} validé avec succès")
    except Exception as e:
        print("⚠️ Erreur dans valider_mouvement_bancaire :", e)


def mettre_facture_en_attente(facture_id: int):
    """Met une facture en statut 'en_attente'."""
    try:
        Factures.objects.filter(id=facture_id).update(statut="en_attente")
        print(f"📄 Facture {facture_id} mise en attente")
        return 200
    except Exception as e:
        print("⚠️ Erreur dans mettre_facture_en_attente :", e)
        return None


def delete_connections(id_pf, societe_id):
    """Supprime les connexions liées à un paiement et met à jour les statuts."""
    try:
        facture_id, mouvement_bancaire_id = delete_paiement_facture(id_pf)

        if facture_id and mouvement_bancaire_id:
            valider_mouvement_bancaire(mouvement_bancaire_id)
            mettre_facture_en_attente(facture_id)

            if supprimer_tva_operation(facture_id, societe_id):
                print(f"🧾 Ligne supprimée dans tva_operations pour facture_id={facture_id}, societe_id={societe_id}")

            print(f"✅ Suppression OK | Facture: {facture_id}, Mouvement: {mouvement_bancaire_id}")
        else:
            print("⚠️ Aucun paiement trouvé avec cet ID")

        return 200
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


@transaction.atomic
def delete_facture_from_db(file_url: str, entreprise_id: int):
    """
    Supprime une facture et toutes les données associées (documents, écritures, lignes)
    en utilisant l’ORM.
    """
    try:
        doc = DocumentsImportes.objects.filter(chemin_stockage=file_url).first()
        if not doc:
            return None, None, None

        facture = Factures.objects.filter(doc_id=doc.id_document, entreprise_id=entreprise_id).first()
        if not facture:
            return None, None, None

        paiement = (
            PaiementsFactures.objects.filter(facture_id=facture.id).first()
            or None
        )

        # Supprimer les lignes et écritures liées
        ecritures = EcrituresComptables.objects.filter(facture_id=facture.id)
        LignesEcritures.objects.filter(id_ecriture__in=ecritures.values_list("id", flat=True)).delete()
        ecritures.delete()

        # Supprimer la facture et le document
        facture.delete()
        doc.delete()

        return facture.id, doc.id_document, paiement.id if paiement else None
    except Exception as e:
        print(f"❌ Erreur suppression facture : {e}")
        return None, None, None
