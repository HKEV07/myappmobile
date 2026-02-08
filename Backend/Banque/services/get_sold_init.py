# base_de_donnée/Banque/get_sold_init.py
from decimal import Decimal
from core.models.models_tables import Releve, MouvementsBancaires
from django.db.models import Q, Sum


def get_last_solde_initial(entreprise_id: int) -> float:
    """
    Récupère le dernier solde initial (solde_init) du relevé le plus récent
    pour une entreprise donnée. 
    
    ✅ STRATÉGIE AMÉLIORÉE:
    1. Cherche le dernier relevé valide (solde_init non-null)
    2. Calcule le solde_fin du relevé = solde_init + mouvements du relevé
    3. Ajoute les mouvements POST-relevé pour avoir la trésorerie actuelle
    
    Cela garantit que la trésorerie des KPIs correspond exactement
    au solde du compte bancaire.

    Args:
        entreprise_id (int): L'ID de l'entreprise

    Returns:
        float: Le solde de trésorerie actuel, ou 0.0 si aucun relevé n'existe
    """
    try:
        from django.utils import timezone
        
        # 🔹 1. Récupérer le dernier relevé valide (solde_init non-null)
        dernier_releve = (
            Releve.objects
            .select_related("compte_bancaire")
            .filter(compte_bancaire__entreprise=entreprise_id, solde_init__isnull=False)
            .order_by("-date_init", "-created_at")
            .first()
        )

        if not dernier_releve:
            print(f"⚠️ Aucun relevé valide (solde_init) trouvé pour entreprise {entreprise_id}, retour 0.0")
            return 0.0
        
        solde_init = float(dernier_releve.solde_init)
        print(f"✅ Dernier relevé trouvé pour entreprise {entreprise_id}:")
        print(f"   - releve_id={dernier_releve.id}")
        print(f"   - date_init={dernier_releve.date_init}")
        print(f"   - date_end={dernier_releve.date_end}")
        print(f"   - solde_init={solde_init}")
        print(f"   - solde_end={dernier_releve.solde_end}")
        
        # 🔹 2. Calculer les mouvements APRÈS la fin du dernier relevé
        # Cela capture tous les mouvements qui ont eu lieu après le relevé
        date_fin_releve = dernier_releve.date_end
        
        mouvements_post_releve = MouvementsBancaires.objects.filter(
            entreprise_id=entreprise_id,
            date_operation__gt=date_fin_releve
        )
        
        credits_post = mouvements_post_releve.filter(sens='CREDIT').aggregate(
            total=Sum('montant')
        )['total'] or Decimal('0.0')
        
        debits_post = mouvements_post_releve.filter(sens='DEBIT').aggregate(
            total=Sum('montant')
        )['total'] or Decimal('0.0')
        
        solde_post_releve = float(credits_post) - float(debits_post)
        
        # 🔹 3. Solde FINAL = solde_end du relevé + mouvements post-relevé
        # (ou équivalent = solde_init + tous les mouvements depuis la date_init)
        solde_final = float(dernier_releve.solde_end or solde_init) + solde_post_releve
        
        print(f"\n🏦 Calcul de la trésorerie actuelle:")
        print(f"   - Solde fin du relevé: {float(dernier_releve.solde_end or solde_init)}")
        print(f"   - Mouvements post-relevé (CREDIT): {float(credits_post)}")
        print(f"   - Mouvements post-relevé (DEBIT): {float(debits_post)}")
        print(f"   - Solde net post-relevé: {solde_post_releve}")
        print(f"   ✅ SOLDE ACTUEL (trésorerie): {solde_final}\n")
        
        return solde_final

    except Exception as e:
        print(f"❌ Erreur lors de la récupération du solde initial pour entreprise {entreprise_id}: {e}")
        import traceback
        traceback.print_exc()
        return 0.0
