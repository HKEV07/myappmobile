from django.db.models import Sum, Q
from django.db.models.functions import TruncMonth

# from Banque.services.get_sold_init import get_last_solde_initial
# NOTE: get_last_solde_initial removed with Banque module



class DashboardService:
    
    @staticmethod
    def get_ventes_kpis(entreprise_id):
        """Récupère les KPIs du bloc Ventes"""
        from core.models.models_tables import  Devis, FacturationFacture, Factures
        import logging
        # Harmonisation des filtres entreprise
        # Utiliser la FK entreprise_0_id pour filtrer correctement les factures/ devis
        total_ventes1 = FacturationFacture.objects.filter(
            entreprise_0_id=entreprise_id,
            statut__iexact='Payée'
        ).aggregate(total=Sum('montant_ttc'))['total'] or 0

        total_ventes2 = Factures.objects.filter(
            entreprise=entreprise_id,
            type_facture__iexact='vente'
        ).aggregate(total=Sum('montant_ttc'))['total'] or 0

        total_ventes = total_ventes1 + total_ventes2
        nb_factures = FacturationFacture.objects.filter(
            entreprise_0_id=entreprise_id
        ).count()

        devis_attente = Devis.objects.filter(
            entreprise_0_id=entreprise_id,
            statut__iexact='Brouillon'
        ).count()

        total_devis = Devis.objects.filter(entreprise_0_id=entreprise_id).count()
        devis_factures = Devis.objects.filter(
            entreprise_0_id=entreprise_id,
            statut__iexact='Facturé'
        ).count()
        taux_conversion = round((devis_factures / total_devis * 100), 1) if total_devis > 0 else 0

        # Debug log
        logging.debug(f"VENTES: total_ventes1={total_ventes1}, total_ventes2={total_ventes2}, nb_factures={nb_factures}, devis_attente={devis_attente}, total_devis={total_devis}, devis_factures={devis_factures}, taux_conversion={taux_conversion}")

        return {
            'total_ventes': float(total_ventes),
            'nb_factures': nb_factures,
            'devis_attente': devis_attente,
            'taux_conversion': taux_conversion
        }
    
    @staticmethod
    def get_ca_par_produit(entreprise_id, limit=5):
        """Récupère le CA par produit (top 5)"""
        from core.models.models_tables import FacturationFacture
        import json, logging

        factures = FacturationFacture.objects.filter(
            entreprise=entreprise_id
        ).values('items')

        produits_dict = {}
        for facture in factures:
            if facture['items']:
                items = json.loads(facture['items']) if isinstance(facture['items'], str) else facture['items']
                for item in items:
                    designation = item.get('designation', 'Produit inconnu')
                    montant = float(item.get('amountHT', 0))
                    if designation in produits_dict:
                        produits_dict[designation] += montant
                    else:
                        produits_dict[designation] = montant

        produits_sorted = sorted(produits_dict.items(), key=lambda x: x[1], reverse=True)[:limit]
        logging.debug(f"CA PAR PRODUIT: {produits_sorted}")
        return [
            {'produit': p[0], 'montant': p[1]}
            for p in produits_sorted
        ]
    
    @staticmethod
    def get_achats_kpis(entreprise_id):
        """Récupère les KPIs du bloc Achats"""
        from core.models.models_tables import Factures
        from datetime import datetime, timedelta
        import logging

        total_achats = Factures.objects.filter(
            entreprise=entreprise_id,
            type_facture='achat'
        ).aggregate(total=Sum('montant_ttc'))['total'] or 0

        nb_fournisseurs = Factures.objects.filter(
            entreprise=entreprise_id,
            type_facture='achat'
        ).values('tiers_id').distinct().count()

        factures_attente = Factures.objects.filter(
            entreprise=entreprise_id,
            type_facture='achat',
            statut_paiement='non_paye'
        ).count()

        six_months_ago = datetime.now() - timedelta(days=180)
        monthly_avg = Factures.objects.filter(
            entreprise=entreprise_id,
            type_facture='achat',
            date_facture__gte=six_months_ago
        ).aggregate(total=Sum('montant_ttc'))['total'] or 0
        moyenne_mensuelle = float(monthly_avg) / 6 if monthly_avg else 0

        logging.debug(f"ACHATS: total_achats={total_achats}, nb_fournisseurs={nb_fournisseurs}, factures_attente={factures_attente}, moyenne_mensuelle={moyenne_mensuelle}")

        return {
            'total_achats': float(total_achats),
            'nb_fournisseurs': nb_fournisseurs,
            'factures_attente': factures_attente,
            'moyenne_mensuelle': round(moyenne_mensuelle, 2)
        }
    
    @staticmethod
    def get_depenses_par_categorie(entreprise_id):
        """Récupère les dépenses par catégorie (toujours retourne un tableau, même vide)"""
        from core.models.models_tables import MouvementsBancaires, ComptesBancaires
        import logging
        
        # 🔑 CORRECTION: Chercher par compte_bancaire_id, pas entreprise_id
        comptes_ids = list(ComptesBancaires.objects.filter(
            entreprise_id=entreprise_id
        ).values_list('id', flat=True))
        
        depenses = MouvementsBancaires.objects.filter(
            compte_bancaire_id__in=comptes_ids,
            sens='DEBIT'
        ).values('categorie').annotate(
            total=Sum('montant')
        ).order_by('-total')[:6]

        result = []
        total_depenses = 0
        for dep in depenses:
            categorie = dep['categorie'] if dep['categorie'] else 'Non catégorisé'
            montant = float(dep['total']) if dep['total'] else 0
            total_depenses += montant
            result.append({
                'categorie': categorie,
                'montant': montant
            })

        if not result:
            result = [{'categorie': 'Non catégorisé', 'montant': 0}]

        logging.debug(f"DEPENSES PAR CATEGORIE: {result}")
        return result
    
    @staticmethod
    def get_flux_tresorerie(entreprise_id, period='historic'):
        """Récupère les flux de trésorerie (entrées, sorties, solde)
        
        ✅ STRATÉGIE:
        - Partir du solde_init du dernier relevé (pas la trésorerie actuelle)
        - Accumuler les mouvements par mois depuis ce point de base
        - Cela garantit une courbe logique commençant au bon niveau
        """
        from core.models.models_tables import MouvementsBancaires, Releve, ComptesBancaires
        from datetime import datetime, timedelta
        import logging
        from django.db.models import Q, Sum
        from django.db.models.functions import TruncMonth

        # 🔹 1. Récupérer tous les comptes bancaires de l'entreprise
        comptes = ComptesBancaires.objects.filter(entreprise_id=entreprise_id).values_list('id', flat=True)
        if not comptes:
            print(f"⚠️ Aucun compte bancaire trouvé pour entreprise {entreprise_id}")
            return []

        # 🔹 2. Récupérer le dernier relevé parmi tous les comptes
        dernier_releve = (
            Releve.objects
            .select_related("compte_bancaire")
            .filter(compte_bancaire_id__in=comptes, solde_init__isnull=False)
            .order_by("-date_init", "-created_at")
            .first()
        )
        
        if not dernier_releve:
            print(f"⚠️ Aucun relevé trouvé pour entreprise {entreprise_id}")
            return []
        
        # Le solde de base pour la courbe doit être le solde ACTUEL
        # Si solde_init est 0, utiliser solde_end comme base
        # Car c'est le solde réel dont on a besoin pour la courbe
        if float(dernier_releve.solde_init or 0) == 0 and float(dernier_releve.solde_end or 0) > 0:
            solde_base = float(dernier_releve.solde_end)
            print(f"   ⚠️ solde_init=0, utilisant solde_end comme base: {solde_base}")
        else:
            solde_base = float(dernier_releve.solde_init)
        
        date_fin_releve = dernier_releve.date_end
        
        print(f"📊 Flux Trésorerie pour entreprise {entreprise_id}:")
        print(f"   - Solde de base (pour la courbe): {solde_base}")
        print(f"   - Date fin du relevé: {date_fin_releve}")

        # 🔹 3. Récupérer les mouvements selon la période sélectionnée
        # 🔑 CORRECTION: Chercher par compte_bancaire_id (pas entreprise_id qui n'est souvent pas rempli)
        if period == '7days':
            start_date = datetime.now() - timedelta(days=7)
        elif period == '30days':
            start_date = datetime.now() - timedelta(days=30)
        else:
            start_date = dernier_releve.date_init  # Historique depuis le début du relevé

        # 🔑 IMPORTANT: Filtrer par compte_bancaire_id au lieu de entreprise_id
        # MAIS: Si compte_bancaire_id n'est pas rempli, chercher aussi par entreprise_id
        query = MouvementsBancaires.objects.filter(
            date_operation__gte=start_date
        ).filter(
            Q(compte_bancaire_id__in=comptes) | Q(entreprise_id=entreprise_id)
        )
        
        print(f"   Mouvements trouvés: {query.count()}")

        # Grouper par mois et calculer crédits/débits
        flux = query.annotate(
            mois=TruncMonth('date_operation')
        ).values('mois').annotate(
            credits=Sum('montant', filter=Q(sens='CREDIT')),
            debits=Sum('montant', filter=Q(sens='DEBIT'))
        ).order_by('mois')

        # 🔹 4. Construire la courbe en accumulant depuis le solde_base
        result = []
        solde_cumule = solde_base
        
        # 🔑 IMPORTANT: Ajouter un point initial au début de la courbe
        # Afficher le solde_init du relevé comme premier point
        result.append({
            'mois': dernier_releve.date_init.strftime('%b %Y'),
            'debits': 0.0,
            'credits': 0.0,
            'solde': round(solde_base, 2)
        })
        
        print(f"\n   📈 Mouvements par mois (construction de la courbe):")
        print(f"      {dernier_releve.date_init.strftime('%b %Y')}: Solde initial = {solde_base:.2f} MAD")
        
        for f in flux:
            credits = float(f['credits'] or 0)
            debits = float(f['debits'] or 0)
            solde_cumule += (credits - debits)
            
            mois_label = f['mois'].strftime('%b %Y') if f['mois'] else 'N/A'
            print(f"      {mois_label}: +{credits:.2f} - {debits:.2f} = Solde cumul {solde_cumule:.2f} MAD")
            
            result.append({
                'mois': mois_label,
                'debits': round(debits, 2),
                'credits': round(credits, 2),
                'solde': round(solde_cumule, 2)
            })
        
        # 🔑 Ajouter le solde_fin du relevé comme point de vérification (dernière date du relevé)
        solde_fin_reel = float(dernier_releve.solde_end)
        print(f"\n   ✅ VÉRIFICATION COHÉRENCE:")
        print(f"      Solde calculé (fin): {solde_cumule:.2f} MAD")
        print(f"      Solde relevé (fin): {solde_fin_reel:.2f} MAD")
        print(f"      Écart: {abs(solde_cumule - solde_fin_reel):.2f} MAD")

        logging.debug(f"FLUX TRESORERIE: {result}")
        print(f"\n   ✅ Courbe générée avec {len(result)} points\n")
        return result