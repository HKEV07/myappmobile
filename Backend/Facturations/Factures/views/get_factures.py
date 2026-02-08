# get_factures.py - VERSION CORRIGÉE
from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from rest_framework.response import Response
from rest_framework import status
from django.db.models import Sum

from core.models.models_tables import (
    FacturationFacture, BonsCommande, Devis,
    PaiementsEffectuesBc, PaiementsEffectues, PaiementsEffectuesFacture
)


def calculate_encaisse_facture(facture):
    """
    Calculer l'encaissement d'une facture en fonction de sa source:
    1. Si liée à un BC: sommer les paiements du BC
    2. Si liée à un Devis: sommer les paiements du Devis
    3. Sinon (facture indépendante): chercher les paiements directs
    """
    total_encaisse = 0.0
    
    # 🔵 Cas 1: Facture liée à un BC
    if facture.bc_numero:
        try:
            bc_paiements = PaiementsEffectuesBc.objects.filter(
                bc_numero__numero=facture.bc_numero
            ).aggregate(
                total=Sum('montant')
            )
            if bc_paiements['total']:
                total_encaisse = float(bc_paiements['total'])
        except Exception as e:
            print(f"⚠️ Erreur lors du calcul des paiements BC: {e}")
    
    # 🟩 Cas 2: Facture liée à un Devis
    elif facture.devis:
        try:
            devis_paiements = PaiementsEffectues.objects.filter(
                devis=facture.devis
            ).aggregate(
                total=Sum('montant')
            )
            if devis_paiements['total']:
                total_encaisse = float(devis_paiements['total'])
        except Exception as e:
            print(f"⚠️ Erreur lors du calcul des paiements Devis: {e}")
    
    # 🔴 Cas 3: Facture indépendante - chercher les paiements directs
    else:
        try:
            facture_paiements = PaiementsEffectuesFacture.objects.filter(
                facture_numero=facture.numero
            ).aggregate(
                total=Sum('montant')
            )
            if facture_paiements['total']:
                total_encaisse = float(facture_paiements['total'])
        except Exception as e:
            print(f"⚠️ Erreur lors du calcul des paiements Facture: {e}")
    
    return total_encaisse



@api_view(["GET"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def get_factures(request):
    """
    Récupérer toutes les factures d'une entreprise
    + paiements BC / devis si include_paiements = true
    """
    entreprise_id = request.query_params.get('entreprise_id') or request.headers.get('Entreprise-ID')

    include_paiements = request.query_params.get("include_paiements", "false").lower() == "true"

    if not entreprise_id:
        return Response(
            {"success": False, "error": "Entreprise-ID manquant dans les headers"},
            status=status.HTTP_400_BAD_REQUEST
        )

    # 🔍 Récupération des factures
    factures = (
        FacturationFacture.objects
        .filter(entreprise_0_id=entreprise_id)
        .select_related("bc", "devis")
        .order_by("-date", "-date_creation")
    )

    results = []

    for f in factures:
        facture_data = {
            "id": f.id,
            "numero": f.numero,
            "client": f.client_name,
            "date": f.date.strftime("%Y-%m-%d") if f.date else None,
            
            # ⭐ CORRECTION: Utiliser les vrais noms de champs du modèle
            "montantHT": float(f.montant_ht) if f.montant_ht else 0,
            "montantTTC": float(f.montant_ttc) if f.montant_ttc else 0,
            "montant_ht": float(f.montant_ht) if f.montant_ht else 0,  # Garder pour compatibilité
            "montant_ttc": float(f.montant_ttc) if f.montant_ttc else 0,  # Garder pour compatibilité
            
            "statut": f.statut,
            "items": f.items,
            "entreprise": f.entreprise,
            "logo": f.logo,
            "client_address": f.client_address,
            "client_complement": f.client_complement,
            "client_postalcode": f.client_postalcode,
            "client_city": f.client_city,
            "client_country": f.client_country,
            "client_ice": f.client_ice,
            "client_telephone": f.client_telephone,
            "intitule": f.intitule,
            "type": f.type,
            "reglement": f.reglement,
            "remise": float(f.remise) if f.remise else 0,
            "sous_total_ht": float(f.sous_total_ht) if f.sous_total_ht else 0,
            "remise_global": float(f.remise_global) if f.remise_global else 0,

            # 🔗 Liens BC / Devis
            "devis_id": f.devis.id if f.devis else None,
            "devis_numero": f.devis_numero,
            "bc_id": f.bc.id if f.bc else None,
            "bc_numero": f.bc_numero,

            # Champs état BC / Devis
            "bc_encaisse": float(f.bc.encaisse) if f.bc and f.bc.encaisse else None,
            "bc_statut": f.bc.statut if f.bc else None,
            "devis_encaisse": float(f.devis.encaisse) if f.devis and f.devis.encaisse else None,
            "devis_statut": f.devis.statut if f.devis else None,

            # ⭐ CORRECTION: Calculer encaisse en fonction de la source (BC ou Devis)
            "encaisse": calculate_encaisse_facture(f),
        }

        # -----------------------------------------
        # 🔁 Récupération des paiements si demandé
        # -----------------------------------------
        if include_paiements:

            # 🟦 Paiements BC
            if f.bc_numero:
                bc_paiements = (
                    PaiementsEffectuesBc.objects
                    .filter(bc_numero__numero=f.bc_numero)
                    .order_by("-date_effectue")
                    .values(
                        "id", "mode_paiement", "montant", "numero_paiement",
                        "date_effectue", "notes", "cheques"
                    )
                )
                facture_data["paiements"] = list(bc_paiements)

            # 🟩 Paiements Devis
            elif f.devis:
                devis_paiements = (
                    PaiementsEffectues.objects
                    .filter(devis=f.devis)
                    .order_by("-date_effectue")
                    .values(
                        "id", "mode_paiement", "montant", "numero_paiement",
                        "date_effectue", "notes", "cheques"
                    )
                )
                facture_data["paiements"] = list(devis_paiements)

            else:
                facture_data["paiements"] = []

        results.append(facture_data)

    return Response({"success": True, "data": results}, status=status.HTTP_200_OK)
