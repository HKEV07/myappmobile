
from django.http import JsonResponse
from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from core.models.models_tables import (
    PaiementsPlanifies, PaiementsEffectues,
    PaiementsPlanifiesBc, PaiementsEffectuesBc,
    Devis, BonsCommande
)
from Facturations.Payments.services.determiner_statut_cheque import determiner_statut_cheque
import json
from datetime import datetime

@api_view(["GET"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def get_cheques_traites(request):
    """
    Récupère tous les chèques et traites des paiements planifiés et effectués
    pour DEVIS et BONS DE COMMANDE pour l'entreprise spécifiée
    """
    try:
        entreprise_id = request.GET.get("entreprise_id") or request.headers.get("Entreprise-ID")
        print("=" * 80)
        print(f"🔍 RECHERCHE DES CHÈQUES ET TRAITES POUR ENTREPRISE ID: {entreprise_id}")
        print("=" * 80)

        # =====================================================================
        # PARTIE 1: PAIEMENTS DEVIS - FILTRÉS PAR ENTREPRISE
        # =====================================================================

        # Récupérer les chèques et traites des paiements planifiés DEVIS
        planifies_devis = list(PaiementsPlanifies.objects.filter(
            devis__entreprise_0_id=entreprise_id,
            statut='planifie',
            mode_paiement__in=['chèque', 'cheque', 'traite']
        ).exclude(
            cheques__isnull=True
        ).exclude(
            cheques="[]"
        ).exclude(
            cheques=""
        ).select_related('devis').order_by('date_planifiee').values(
            'statut', 'mode_paiement', 'id', 'numero_paiement', 'montant',
            'date_planifiee', 'cheques', 'devis__numero', 'devis__client_name',
            'date_creation', 'devis__entreprise_0_id'
        ))

        print(f"\n📋 Paiements planifiés DEVIS trouvés: {len(planifies_devis)}")

        # Récupérer les chèques et traites des paiements effectués DEVIS
        effectues_devis = list(PaiementsEffectues.objects.filter(
            devis__entreprise_0_id=entreprise_id,
            mode_paiement__in=['chèque', 'cheque', 'traite']
        ).exclude(
            cheques__isnull=True
        ).exclude(
            cheques="[]"
        ).exclude(
            cheques=""
        ).select_related('devis').order_by('-date_effectue').values(
            'statut', 'mode_paiement', 'id', 'numero_paiement', 'montant',
            'date_effectue', 'cheques', 'devis__numero', 'devis__client_name',
            'date_creation', 'devis__entreprise_0_id'
        ))

        print(f"📋 Paiements effectués DEVIS trouvés: {len(effectues_devis)}")

        # =====================================================================
        # PARTIE 2: PAIEMENTS BONS DE COMMANDE - FILTRÉS PAR ENTREPRISE
        # =====================================================================

        # Récupérer les chèques et traites des paiements planifiés BC
        planifies_bc = list(PaiementsPlanifiesBc.objects.filter(
            bc_numero__entreprise_id=entreprise_id,
            statut='planifie',
            mode_paiement__in=['chèque', 'cheque', 'traite']
        ).exclude(
            cheques__isnull=True
        ).exclude(
            cheques="[]"
        ).exclude(
            cheques=""
        ).select_related('bc_numero').order_by('date_planifiee').values(
            'statut', 'mode_paiement', 'id', 'numero_paiement', 'montant',
            'date_planifiee', 'cheques', 'bc_numero__numero', 'bc_numero__client_name',
            'date_creation', 'bc_numero__entreprise_id'
        ))

        print(f"📋 Paiements planifiés BC trouvés: {len(planifies_bc)}")

        # Récupérer les chèques et traites des paiements effectués BC
        effectues_bc = list(PaiementsEffectuesBc.objects.filter(
            bc_numero__entreprise_id=entreprise_id,
            mode_paiement__in=['chèque', 'cheque', 'traite']
        ).exclude(
            cheques__isnull=True
        ).exclude(
            cheques="[]"
        ).exclude(
            cheques=""
        ).select_related('bc_numero').order_by('-date_effectue').values(
            'statut', 'mode_paiement', 'id', 'numero_paiement', 'montant',
            'date_effectue', 'cheques', 'bc_numero__numero', 'bc_numero__client_name',
            'date_creation', 'bc_numero__entreprise_id'
        ))

        print(f"📋 Paiements effectués BC trouvés: {len(effectues_bc)}")
        print("-" * 80)

        # =====================================================================
        # PARTIE 3: FORMATAGE DES RÉSULTATS
        # =====================================================================

        instruments_financiers = []
        instrument_id = 1

        # Fonction pour traiter les paiements (DEVIS ou BC)
        def traiter_paiements(paiements_list, source_label):
            nonlocal instrument_id

            for p in paiements_list:
                type_paiement = 'planifie' if source_label in ['DEVIS Planifié', 'BC Planifié'] else 'effectue'
                source_document = 'devis' if 'DEVIS' in source_label else 'bc'
                paiement_id = p['id']
                numero_paiement = p['numero_paiement']
                mode_paiement_raw = p['mode_paiement']
                montant_total = p['montant']
                date_echeance_base = p.get('date_planifiee') or p.get('date_effectue')
                statut = p['statut']
                cheques_raw = p['cheques']
                numero_document = p[f"{source_document}__{'numero' if source_document == 'devis' else 'numero'}"]
                client_nom = p[f"{source_document}__{'client_name' if source_document == 'devis' else 'client_name'}"]
                date_creation = p['date_creation']
                entreprise_id_doc = p[f"{source_document}__{'entreprise_0_id' if source_document == 'devis' else 'entreprise_id'}"]

                print(f"\n🔄 Traitement paiement {source_label}: {numero_paiement}")
                print(f"   Source: {source_document} | Mode: {mode_paiement_raw} | Montant: {montant_total} MAD | Entreprise: {entreprise_id_doc}")

                # Vérification de sécurité - s'assurer que l'entreprise correspond
                if str(entreprise_id_doc) != str(entreprise_id):
                    print(f"   ⚠️  ATTENTION: Incohérence entreprise - document: {entreprise_id_doc} vs requête: {entreprise_id}")
                    continue

                cheques_data = []
                if cheques_raw:
                    if isinstance(cheques_raw, str):
                        try:
                            cheques_data = json.loads(cheques_raw)
                            print(f"   ✅ {len(cheques_data)} chèque(s)/traite(s) parsé(s)")
                        except json.JSONDecodeError as e:
                            print(f"   ❌ Erreur parsing JSON: {e}")
                            cheques_data = []
                    elif isinstance(cheques_raw, list):
                        cheques_data = cheques_raw
                        print(f"   ✅ {len(cheques_data)} chèque(s)/traite(s) (liste)")

                # Créer un instrument pour chaque chèque/traite
                for index, cheque in enumerate(cheques_data):
                    mode_paiement = mode_paiement_raw.lower()
                    statut_calcule = determiner_statut_cheque(type_paiement, mode_paiement_raw)

                    # Déterminer le type (Chèque ou Traite)
                    if mode_paiement in ['chèque', 'cheque']:
                        type_instrument = 'Chèque'
                    else:
                        type_instrument = 'Traite'

                    # Générer un numéro unique pour l'instrument
                    numero_base = numero_paiement.split('-')[-1] if '-' in numero_paiement else numero_paiement
                    numero_instrument = f"{type_instrument[0]}-{numero_base}-{index+1}"

                    # Extraire la date d'échéance
                    date_echeance = cheque.get('date_echeance') or cheque.get('echeance')
                    if not date_echeance and date_echeance_base:
                        date_echeance = date_echeance_base.strftime('%Y-%m-%d') if hasattr(date_echeance_base, 'strftime') else date_echeance_base

                    # Retourner uniquement le numéro sans préfixe
                    document_id = numero_document if numero_document else f"{paiement_id:03d}"

                    instrument_data = {
                        "id": instrument_id,
                        "paiement_id": paiement_id,
                        "type_paiement": type_paiement,
                        "source_document": source_document,
                        "type": type_instrument,
                        "numero": numero_instrument,
                        "numero_paiement_origine": numero_paiement,
                        "client_nom": client_nom or "Client inconnu",
                        "facture_id": document_id,
                        "montant": float(cheque.get('montant', montant_total)),
                        "date_echeance": date_echeance,
                        "statut": statut_calcule,
                        "banque": cheque.get('banque', ''),
                        "numero_cheque": cheque.get('numero_cheque') or cheque.get('numero', ''),
                        "date_creation": date_creation.strftime('%Y-%m-%d %H:%M:%S') if date_creation and hasattr(date_creation, 'strftime') else "",
                        "entreprise_id": entreprise_id_doc
                    }

                    instruments_financiers.append(instrument_data)
                    print(f"   ✅ Instrument #{instrument_id}: {numero_instrument} - {statut_calcule} ({source_document.upper()}) - Entreprise: {entreprise_id_doc}")
                    instrument_id += 1

        # Traiter tous les paiements DEVIS
        # print("\n📊 TRAITEMENT DES PAIEMENTS DEVIS")
        # print("-" * 80)
        traiter_paiements(planifies_devis, "DEVIS Planifié")
        traiter_paiements(effectues_devis, "DEVIS Effectué")

        # Traiter tous les paiements BC
        # print("\n📊 TRAITEMENT DES PAIEMENTS BC")
        # print("-" * 80)
        # traiter_paiements(planifies_bc, "BC Planifié")
        # traiter_paiements(effectues_bc, "BC Effectué")

        # print("\n" + "=" * 80)
        # print(f"🎯 RÉSULTAT FINAL:")
        # print(f"   - Total instruments: {len(instruments_financiers)}")
        # print(f"   - Depuis DEVIS: {len([i for i in instruments_financiers if i['source_document'] == 'devis'])}")
        # print(f"   - Depuis BC: {len([i for i in instruments_financiers if i['source_document'] == 'bc'])}")
        # print(f"   - Entreprise ID: {entreprise_id}")
        # print("=" * 80 + "\n")

        return JsonResponse({
            "success": True,
            "instruments": instruments_financiers,
            "total": len(instruments_financiers),
            "entreprise_id": entreprise_id,
            "debug": {
                "devis": {
                    "planifies_trouves": len(planifies_devis),
                    "effectues_trouves": len(effectues_devis),
                    "instruments_crees": len([i for i in instruments_financiers if i['source_document'] == 'devis'])
                },
                "bc": {
                    "planifies_trouves": len(planifies_bc),
                    "effectues_trouves": len(effectues_bc),
                    "instruments_crees": len([i for i in instruments_financiers if i['source_document'] == 'bc'])
                },
                "total_instruments": len(instruments_financiers),
                "entreprise_id": entreprise_id,
                "timestamp": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
        }, status=200)

    except Exception as e:
        print(f"❌ Erreur générale: {e}")
        import traceback
        traceback.print_exc()
        return JsonResponse({
            "success": False,
            "error": str(e)
        }, status=500)
