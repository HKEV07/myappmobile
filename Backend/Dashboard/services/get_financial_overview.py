from decimal import Decimal
from Banque.services.get_sold_init import get_last_solde_initial
from core.models.models_tables import Factures, ComptesBancaires, MouvementsBancaires, FacturationFacture
from django.db.models import Q, Sum
from django.utils import timezone
from datetime import timedelta


def get_all_compte_bancaire_ids():
    """
    Récupère tous les IDs des comptes bancaires.
    """
    return list(ComptesBancaires.objects.values_list('id', flat=True))


def calculer_solde(compte_bancaire_id, date_debut=None, date_fin=None):
    """
    Calcule le solde d'un compte bancaire (CREDIT - DEBIT), optionnellement sur une période.
    """
    mouvements = MouvementsBancaires.objects.filter(compte_bancaire_id=compte_bancaire_id)

    if date_debut and date_fin:
        mouvements = mouvements.filter(date_operation__range=[date_debut, date_fin])

    solde_credit = mouvements.filter(sens='CREDIT').aggregate(total=Sum('montant'))['total'] or Decimal('0.0')
    solde_debit = mouvements.filter(sens='DEBIT').aggregate(total=Sum('montant'))['total'] or Decimal('0.0')

    return float(solde_credit - solde_debit)


def get_compte_bancaire_par_email(entreprise_id):
    """
    Récupère un compte bancaire associé à l'entreprise.
    """
    compte = ComptesBancaires.objects.filter(entreprise_id=entreprise_id).first()
    return compte.id if compte else None


def get_financial_overview(compte_bancaire_id, entreprise_id, date_debut=None, date_fin=None):
    """
    Récupère un aperçu financier (CA, charges, résultat, solde) basé sur les MOUVEMENTS BANCAIRES.
    Si aucune date n'est fournie, utilise les 12 derniers mois par défaut.
    """
    try:
        from core.models.models_tables import MouvementsBancaires
        import logging
        logger = logging.getLogger(__name__)
        
        print(f"\n🔍 [FINANCIAL OVERVIEW] Début du calcul pour entreprise_id={entreprise_id}, compte_bancaire_id={compte_bancaire_id}")
        
        # 🔹 Définir les dates par défaut (12 derniers mois)
        if date_debut is None or date_fin is None:
            date_fin = timezone.now().date()
            date_debut = date_fin - timedelta(days=365)
            print(f"📅 [FINANCIAL OVERVIEW] Dates par défaut (12 derniers mois) : {date_debut} à {date_fin}")
        else:
            print(f"📅 [FINANCIAL OVERVIEW] Dates fournies : {date_debut} à {date_fin}")

        # 🔹 1. Chiffre d'affaires (CRÉDITS = RENTRÉES)
        print(f"\n💰 [FINANCIAL OVERVIEW] Recherche CA (mouvements CREDIT)")
        
        # 🔑 CORRECTION: Chercher par compte_bancaire_id, pas juste entreprise_id
        # car les mouvements ne sont souvent pas liés directement à entreprise_id
        comptes_ids = list(ComptesBancaires.objects.filter(
            entreprise_id=entreprise_id
        ).values_list('id', flat=True))
        
        ca_mouvements = MouvementsBancaires.objects.filter(
            compte_bancaire_id__in=comptes_ids,
            sens='CREDIT',
            date_operation__range=[date_debut, date_fin]
        )
        ca_count = ca_mouvements.count()
        ca = ca_mouvements.aggregate(total=Sum('montant'))['total'] or Decimal('0.0')
        print(f"   Nombre de mouvements CA trouvés : {ca_count}")
        print(f"   CA calculé (par mouvements bancaire) : {ca} MAD")

        # ------------------
        # Fallback : si aucun mouvement bancaire CREDIT n'est présent,
        # basculer vers la somme des factures payées / ventes (montant_ttc)
        # ------------------
        if ca == Decimal('0.0'):
            try:
                print("   Aucun mouvement CREDIT trouvé : utilisation du total des factures payées comme fallback")
                # Ne compter que les factures *payées* et dans la plage de dates demandée
                ca_from_factures1 = FacturationFacture.objects.filter(
                    entreprise_0_id=entreprise_id,
                    statut__iexact='Payée',
                    date__range=[date_debut, date_fin]
                ).aggregate(total=Sum('montant_ttc'))['total'] or Decimal('0.0')

                ca_from_factures2 = Factures.objects.filter(
                    entreprise=entreprise_id,
                    type_facture__iexact='vente'
                ).filter(
                    Q(statut__iexact='Payée') | Q(statut_paiement__iexact='Payée'),
                    date_facture__range=[date_debut, date_fin]
                ).aggregate(total=Sum('montant_ttc'))['total'] or Decimal('0.0')

                ca_fallback = (ca_from_factures1 + ca_from_factures2) or Decimal('0.0')
                print(f"   CA fallback depuis factures payées/ventes : {ca_fallback} MAD")
                ca = ca_fallback
            except Exception as e:
                print(f"   ⚠️ Erreur lors du fallback CA depuis factures : {e}")
                # garder ca à 0 si erreur

        # 🔹 2. Charges/Dépenses (DÉBITS = SORTIES)
        print(f"\n💸 [FINANCIAL OVERVIEW] Recherche Charges (mouvements DEBIT)")
        # ✅ CORRECTION : Chercher par compte_bancaire_id
        charges_mouvements = MouvementsBancaires.objects.filter(
            compte_bancaire_id__in=comptes_ids,
            sens='DEBIT',
            date_operation__range=[date_debut, date_fin]
        )
        charges_count = charges_mouvements.count()
        charges = charges_mouvements.aggregate(total=Sum('montant'))['total'] or Decimal('0.0')
        print(f"   Nombre de mouvements Charges trouvés : {charges_count}")
        print(f"   Charges calculées : {charges} MAD")

        # 🔹 3. Solde initial / Trésorerie actuelle
        # ✅ IMPORTANTE: get_last_solde_initial() retourne la trésorerie ACTUELLE
        # (= solde_fin du relevé + mouvements post-relevé)
        # Elle est INDÉPENDANTE de la période de dates sélectionnée.
        # C'est la trésorerie "aujourd'hui", pas la trésorerie "au début de la période"
        treasorerie_actuelle = get_last_solde_initial(entreprise_id)
        print(f"\n🏦 [FINANCIAL OVERVIEW] Trésorerie actuelle (depuis get_last_solde_initial): {treasorerie_actuelle}")

        # 🔹 4. Solde final = Trésorerie actuelle
        # La trésorerie ne change pas en fonction de la période sélectionnée
        # Seuls les CA et Charges varient selon la période
        solde_final = treasorerie_actuelle
        
        print(f"   Solde final (trésorerie): {solde_final}")

        # 🔹 5. Résultat (basé sur la période sélectionnée)
        resultat = float(ca) - float(charges)
        print(f"\n✅ [FINANCIAL OVERVIEW] Résultat : {resultat} MAD")
        print(f"📊 [FINANCIAL OVERVIEW] Récapitulatif :")
        print(f"   - CA (crédits): {float(ca)}")
        print(f"   - Charges (débits): {float(charges)}")
        print(f"   - Résultat: {resultat}")
        print(f"   - Trésorerie: {solde_final}\n")

        return {
            "chiffre_affaires": float(ca),
            "charges_exploitation": float(charges),
            "resultat_exploitation": resultat,
            "solde_tresorerie": solde_final,
            "date_debut": str(date_debut),
            "date_fin": str(date_fin)
        }

    except Exception as e:
        import logging
        import traceback
        logger = logging.getLogger(__name__)
        print(f"\n❌ [FINANCIAL OVERVIEW] Erreur lors du calcul financier : {e}")
        traceback.print_exc()
        logger.error(f"❌ Erreur lors du calcul financier : {e}", exc_info=True)
        return None


def get_financial_overview_with_new_invoice(compte_bancaire_id, new_invoice):
    """
    Met à jour l'aperçu financier avec une nouvelle facture.
    """
    overview = get_financial_overview(compte_bancaire_id)
    if overview is None:
        return None

    statut_ok = ('valide', 'en_attente')
    invoice_type = new_invoice.get('type', '').lower()
    montant = float(new_invoice.get('montant_ht', 0))

    if new_invoice.get('statut') in statut_ok:
        if invoice_type == 'facture de vente':
            overview['chiffre_affaires'] += montant
        elif invoice_type in ('facture d\'achat', 'achat'):
            overview['charges_exploitation'] += montant

    overview['resultat_exploitation'] = overview['chiffre_affaires'] - overview['charges_exploitation']
    return overview