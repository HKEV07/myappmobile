from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from core.models.models_tables import GsMouvementsStock


class GetMouvementsByClientAPIView(APIView):

    def get(self, request, client_id):  # 👈 Changé en client_id
        try:
            entreprise_id = request.query_params.get('entreprise_id') or request.headers.get('Entreprise-ID')            
            print(f"🔍 Recherche mouvements pour client ID: {client_id}")

            mouvements_qs = (
                GsMouvementsStock.objects
                .filter(
                    id_entreprise=entreprise_id,
                    type_mouvement="Sortie",
                    client=str(client_id)  # 👈 Cherche par ID stocké comme string
                )
                .select_related("id_stock")
                .order_by("-date_mouvement", "-date_creation")
            )

            # Formatage
            mouvements = []
            for m in mouvements_qs:
                mouvements.append({
                    "id_mouvement": m.id_mouvement,
                    "type_mouvement": m.type_mouvement,
                    "quantite": m.quantite,
                    "prix_unitaire": float(m.prix_unitaire or 0),
                    "montant": float(m.montant or 0),
                    "document": m.document,
                    "origine": m.origine,
                    "commentaire": m.commentaire,
                    "date_mouvement": m.date_mouvement,
                    "date_creation": m.date_creation,
                    "client": m.client,
                    "ref": m.id_stock.ref if m.id_stock else None,
                    "article": m.id_stock.nom if m.id_stock else None,
                })

            print(f"✅ {len(mouvements)} mouvements trouvés pour client ID {client_id}")

            return Response({"mouvements": mouvements}, status=200)

        except Exception as e:
            print(f"❌ Erreur get_mouvements_by_client: {e}")
            return Response({"error": str(e)}, status=500)
