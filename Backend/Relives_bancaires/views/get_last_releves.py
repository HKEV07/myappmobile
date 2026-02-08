from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.utils.timezone import localtime
from core.models.models_tables import Releve, ComptesBancaires


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_last_releves(request):
    """
    Récupère les 4 derniers relevés bancaires avec informations de compte
    """

    try:
        # 1️⃣ Récupération entreprise via JWT
        entreprise_id = request.query_params.get('entreprise_id') 


        if not entreprise_id:
            return Response({
                "success": False,
                "error": "ID entreprise non trouvé dans le token"
            }, status=400)

        # 2️⃣ Jointure ORM Releve + ComptesBancaires
        releves = (
            Releve.objects
            .filter(compte_bancaire__entreprise_id=entreprise_id)
            .select_related("compte_bancaire")
            .order_by("-created_at")[:4]
        )

        # 3️⃣ Formatage
        formatted_releves = []

        for r in releves:

            cb = r.compte_bancaire
            nom_banque = cb.nom_banque if cb else None
            iban = cb.iban if cb else None

            # ➤ Si pas de nom banque → utiliser IBAN masqué
            if not nom_banque and iban:
                iban_masked = f"****{iban[-4:]}" if len(iban) > 4 else iban
                nom_banque = f"Compte {iban_masked}"
            elif not nom_banque:
                nom_banque = "Banque non spécifiée"

            solde_init = r.solde_init or 0
            solde_end = r.solde_end or 0

            formatted_releves.append({
                "id": r.id,
                "bank": nom_banque,
                "dateDebut": r.date_init.strftime("%d/%m/%Y") if r.date_init else "N/A",
                "dateFin": r.date_end.strftime("%d/%m/%Y") if r.date_end else "N/A",
                "soldeDebut": f"{solde_init:,.2f} MAD".replace(',', ' ').replace('.', ',').replace(' ', '.'),
                "soldeFin": f"{solde_end:,.2f} MAD".replace(',', ' ').replace('.', ',').replace(' ', '.'),
            })

        return Response({
            "success": True,
            "releves": formatted_releves,
            "count": len(formatted_releves)
        })

    except Exception as e:
        print("❌ Erreur récupération relevés:", e)
        return Response({
            "success": False,
            "error": str(e)
        }, status=500)
