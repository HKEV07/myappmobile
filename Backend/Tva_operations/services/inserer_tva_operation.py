
from core.models.models_tables import  Factures
from Tva_operations.models import TvaOperations

def inserer_tva_operation(facture_id, societe_id):
    try:
        facture = Factures.objects.get(id=facture_id, entreprise_id=societe_id)
    except Factures.DoesNotExist:
        print("❌ Facture non trouvée")
        return

    # Déterminer le type d’opération
    if facture.type_facture == "vente":
        type_op = "collectée"
        compte_comptable = 44571
    elif facture.type_facture == "achat":
        type_op = "déductible"
        compte_comptable = 44566
    else:
        print("❌ Type de facture inconnu :", facture.type_facture)
        return

    # Calcul du taux (éviter division par zéro)
    taux = (facture.montant_tva / facture.montant_ht * 100) if facture.montant_ht else 0

    # Vérifier l'existence d'un doublon
    doublon = TvaOperations.objects.filter(
        facture=facture,
        societe_id=societe_id,
        type_op=type_op,
        montant_ht=facture.montant_ht,
        tva=facture.montant_tva,
        taux=taux,
        compte_comptable=compte_comptable,
        date_op=facture.date_facture
    ).first()
    if doublon:
        print("❌ Doublon détecté : cette opération TVA existe déjà (id={})".format(doublon.id))
        return None

    # Insertion avec ORM
    tva_op = TvaOperations.objects.create(
        facture=facture,
        societe_id=societe_id,
        type_op=type_op,
        montant_ht=facture.montant_ht,
        tva=facture.montant_tva,
        taux=taux,
        compte_comptable=compte_comptable,
        date_op=facture.date_facture
    )

    print(f"✅ Ligne TVA insérée avec succès (id={tva_op.id})")
    return tva_op.id
