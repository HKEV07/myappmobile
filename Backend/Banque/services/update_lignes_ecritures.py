from core.models.models_tables import LignesEcritures, EcrituresComptables, Factures

def update_lignes_ecritures_compte_by_mouvement(mouvement_id, type_value):
    """
    Met à jour la deuxième ligne d'écriture liée à un mouvement bancaire :
    - Si la facture liée est de type achat, met le compte à 441100
    - Si la facture liée est de type vente, met le compte à 342100
    """
    print(f"🔄 Mise à jour des lignes d'écriture pour le mouvement id={mouvement_id}...")
    if not mouvement_id:
        print("[DEBUG] Aucun mouvement_id fourni.")
        return False
    # Trouver l'écriture comptable liée au mouvement
    ecriture = EcrituresComptables.objects.filter(mouvement_id=mouvement_id).first()
    if not ecriture:
        print(f"[DEBUG] Aucune écriture comptable trouvée pour mouvement_id={mouvement_id}.")
        return False
    # Récupérer toutes les lignes d'écriture liées à cette écriture
    lignes = LignesEcritures.objects.filter(id_ecriture=ecriture).order_by('id')
    if lignes.count() < 2:
        print(f"[DEBUG] Moins de 2 lignes d'écriture pour écriture id={ecriture.id}.")
        return False
    # Chercher la ligne à mettre à jour (celle qui n'est pas 514000)
    ligne_a_modifier = None
    for ligne in lignes:
        if ligne.compte_comptable != 514000:
            ligne_a_modifier = ligne
            break
    if not ligne_a_modifier:
        print(f"[DEBUG] Aucune ligne à modifier trouvée (toutes sont 514000) pour écriture id={ecriture.id}.")
        return False
    # Déterminer le compte à appliquer selon le libellé de la ligne
    libelle_ligne = (type_value or '').lower()
    print(f"🔍 Mise à jour de la ligne d'écriture id={ligne_a_modifier.id} avec libellé '{libelle_ligne}'")
    if 'achat' in libelle_ligne:
        compte = 441100
    elif 'vente' in libelle_ligne:
        compte = 342100
    else:
        print(f"[DEBUG] Impossible de déterminer le type (achat/vente) via libellé_ligne: '{libelle_ligne}'")
        return False
    print(f"✏️ Mise à jour de la ligne d'écriture id={ligne_a_modifier.id} avec le compte {compte}")
    ligne_a_modifier.compte_comptable = compte
    ligne_a_modifier.save()
    print(f"✅ Ligne d'écriture id={ligne_a_modifier.id} mise à jour avec succès.")
    return True
