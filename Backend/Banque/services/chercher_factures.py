from decimal import Decimal
from datetime import date
from core.models.models_tables import Factures, PlanComptable

def chercher_facturees(type_facture=None, entreprise_id=None):
    """
    Retourne les factures d'une entreprise pour un type donné (achat/vente),
    avec les champs simplifiés pour l'affichage + compte tiers.
    """

    if not entreprise_id:
        print("❌ entreprise_id manquant")
        return []

    try:
        # 🔹 Filtrage des factures
        queryset = Factures.objects.filter(entreprise_id=entreprise_id).select_related('tiers')
        if type_facture:
            queryset = queryset.filter(type_facture=type_facture)
        queryset = queryset.order_by('-date_facture')

        # 🔹 Transformation en liste de dict
        data = []
        for f in queryset:
            # 📌 Récupérer le compte tiers du plan comptable
            compte_tiers = None
            if f.tiers_id:
                # Chercher le compte principal dans PlanComptable pour ce tiers
                # Le compte tiers pour un client est de classe 411xxx (clients)
                # Le compte tiers pour un fournisseur est de classe 401xxx (fournisseurs)
                if f.type_facture == 'vente':
                    # Pour une vente, le tiers est un CLIENT → compte 411xxx
                    compte = PlanComptable.objects.filter(
                        entreprise_id=entreprise_id,
                        compte_principal__startswith='411'
                    ).first()
                elif f.type_facture == 'achat':
                    # Pour un achat, le tiers est un FOURNISSEUR → compte 401xxx
                    compte = PlanComptable.objects.filter(
                        entreprise_id=entreprise_id,
                        compte_principal__startswith='401'
                    ).first()
                else:
                    compte = None
                
                if compte:
                    compte_tiers = compte.compte_principal
            
            row = {
                'id': f.id,
                'numero_facture': f.numero_facture,  # 🆕 Ajouter le numéro de facture
                'date': f.date_facture.strftime('%d/%m/%Y') if f.date_facture else None,
                'libelle': f.numero_facture,
                'montant': float(f.montant_ttc) if f.montant_ttc is not None else None,
                'compte_tiers': compte_tiers,  # 📌 Nouveau champ
            }
            data.append(row)

        print(data)
        return data

    except Exception as e:
        print(f"❌ Erreur lors de l'extraction des factures : {e}")
        return []
