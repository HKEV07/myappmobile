# from django.db import transaction
# from django.db.models import F
# from core.models.models_tables import Factures ,MouvementsBancaires, PaiementsFactures
# from openai import AzureOpenAI
# from dotenv import load_dotenv
# import os
# from decimal import Decimal
# import json
# from .get_selected_factures_columns import get_selected_factures_columns
# from .get_selected_mouvements_bancaires_columns import get_selected_mouvements_bancaires_columns
# from .get_montant_factures import get_montant_factures
# from .get_montant_mouvements_bancaires import get_montant_mouvements_bancaires

# # Charger les variables d’environnement
# load_dotenv()
# api_key = os.getenv("AZURE_OPENAI_KEY")
# endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
# deployment_name = os.getenv("AZURE_OPENAI_DEPLOYMENT")

# if not api_key or not endpoint or not deployment_name:
#     raise RuntimeError("⚠️ Variables d’environnement manquantes pour Azure OpenAI.")

# # Client Azure
# client = AzureOpenAI(
#     api_key=api_key,
#     azure_endpoint=endpoint,
#     api_version="2024-02-15-preview"
# )

# def decimal_to_float(value):
#     """Convertit un Decimal en float pour JSON."""
#     return float(value) if isinstance(value, Decimal) else value


# def link_between_movements_and_invoices(entreprise_id: int, email: str):
#     """
#     Associe automatiquement les mouvements bancaires aux factures correspondantes
#     en utilisant Azure OpenAI pour générer la logique de correspondance.
#     """
#     try:
#         # 1️⃣ Récupérer les données ORM
#         invoices = get_selected_factures_columns(entreprise_id)
#         mouvements = get_selected_mouvements_bancaires_columns(entreprise_id)
#         print(f"✅ {len(invoices)} factures, {len(mouvements)} mouvements trouvés")

#     except Exception as e:
#         return json.dumps({"error": f"❌ Erreur récupération données: {e}"}), 400

#     try:
#         # 2️⃣ Préparer le prompt IA
#         system_prompt = """
#         You are an accountant specialized in mapping bank movements to their corresponding invoices.
#         You will be given two lists:
#         - invoices: list of dicts with id, date_facture, montant_ttc, and client/supplier names
#         - mouvements: list of dicts with id, date_operation, montant, and description (libelle)
#         Your task:
#         1. Match each bank movement to an invoice when both the montant and date are similar (±7 days acceptable).
#         2. Output ONLY a valid SQL INSERT statement for table paiements_factures:
#            facture_id, mouvement_bancaire_id, montant_paye, date_paiement, mode_paiement.
#         3. Guess mode_paiement from libelle if possible (e.g., 'Virement' → 'Virement bancaire').
#         Output only SQL, no explanations.
#         """

#         user_prompt = f"""
#         Invoices:
#         {invoices}

#         Bank movements:
#         {mouvements}
#         """

#         # 3️⃣ Appel Azure OpenAI
#         response = client.chat.completions.create(
#             model=deployment_name,
#             messages=[
#                 {"role": "system", "content": system_prompt},
#                 {"role": "user", "content": user_prompt},
#             ],
#         )

#         sql_output = response.choices[0].message.content.strip()
#         print("✅ SQL généré par Azure :", sql_output)

#         # 4️⃣ Nettoyage du texte
#         sql_query = sql_output.replace("```sql", "").replace("```", "").strip()

#         # 5️⃣ Extraction des tuples VALUES
#         if "VALUES" not in sql_query:
#             return json.dumps({"error": "⚠️ Aucun bloc VALUES trouvé dans la réponse IA."}), 400

#         values_part = sql_query.split("VALUES")[1].strip().rstrip(";")
#         tuples = [t.strip() for t in values_part.split("),") if t.strip()]

#         inserted_links = []

#         # 6️⃣ Boucle d’insertion ORM sécurisée
#         with transaction.atomic():
#             for t in tuples:
#                 t = t.strip("() ")
#                 fields = [f.strip().strip("'") for f in t.split(",")]

#                 facture_id = int(fields[0])
#                 mouvement_id = int(fields[1])
#                 montant = Decimal(fields[2])
#                 date_paiement = fields[3].strip("'")
#                 mode_paiement = fields[4].strip("'")

#                 montant_facture = get_montant_factures(facture_id)
#                 montant_mouvement = get_montant_mouvements_bancaires(mouvement_id)
#                 montant_facture = Decimal(montant_facture)
#                 montant_mouvement = Decimal(montant_mouvement)

#                 # Vérification simple de cohérence
#                 if montant_facture and montant_mouvement and abs(montant_facture - montant_mouvement) < Decimal("0.01"):
#                     PaiementsFactures.objects.create(
#                         facture_id=facture_id,
#                         mouvement_bancaire_id=mouvement_id,
#                         montant_paye=montant,
#                         date_paiement=date_paiement,
#                         mode_paiement=mode_paiement,
#                     )
#                     inserted_links.append({
#                         "facture_id": facture_id,
#                         "mouvement_id": mouvement_id,
#                         "montant": decimal_to_float(montant),
#                         "date_paiement": date_paiement,
#                         "mode_paiement": mode_paiement
#                     })

#         print(f"✅ {len(inserted_links)} paiements ajoutés avec succès.")
#         return json.dumps({"inserted": inserted_links})

#     except Exception as e:
#         print("❌ Erreur pendant le matching ou insertion :", e)
#         # ❌ Erreur pendant le matching ou insertion : Object of type Decimal is not JSON serializable
#         return json.dumps({"error": str(e)}), 500


from django.db import transaction
from core.models.models_tables import PaiementsFactures
from .get_selected_factures_columns import get_selected_factures_columns
from .get_selected_mouvements_bancaires_columns import get_selected_mouvements_bancaires_columns

from datetime import timedelta
from decimal import Decimal

DATE_TOLERANCE_DAYS = 7
AMOUNT_TOLERANCE = Decimal("0.01")

MODE_PAIEMENT_KEYWORDS = {
    "virement": "Virement bancaire",
    "cheque": "Chèque",
    "chèque": "Chèque",
    "cb": "Carte bancaire",
    "carte": "Carte bancaire",
    "espece": "Espèces",
    "espèce": "Espèces",
    "cash": "Espèces",
}

def guess_mode_paiement(libelle: str) -> str:
    print(f"🔍 Analyse libellé : {libelle}")
    if not libelle:
        print("⚠️ Libellé vide → mode inconnu")
        return "Inconnu"

    l = libelle.lower()
    for key, value in MODE_PAIEMENT_KEYWORDS.items():
        if key in l:
            print(f"✅ Mot-clé trouvé '{key}' → {value}")
            return value

    print("ℹ️ Aucun mot-clé trouvé → Virement bancaire (par défaut)")
    return "Virement bancaire"


def link_between_movements_and_invoices(entreprise_id: int):
    print("🚀 Début rapprochement bancaire SANS IA")
    print(f"🏢 Entreprise ID : {entreprise_id}")

    invoices = get_selected_factures_columns(entreprise_id)
    mouvements = get_selected_mouvements_bancaires_columns(entreprise_id)

    print(f"📄 Factures trouvées : {len(invoices)}")
    print(f"🏦 Mouvements bancaires trouvés : {len(mouvements)}")

    inserted = []
    used_factures = set()
    used_mouvements = set()

    from datetime import datetime, date
    with transaction.atomic():
        for facture in invoices:
            facture_id = facture["id"]
            montant_facture = Decimal(facture["montant_ttc"])
            date_facture = facture["date_facture"]
            # Conversion date_facture si string
            if isinstance(date_facture, str):
                try:
                    date_facture = datetime.strptime(date_facture, "%Y-%m-%d").date()
                except Exception:
                    try:
                        date_facture = datetime.strptime(date_facture, "%Y-%m-%dT%H:%M:%S").date()
                    except Exception:
                        print(f"❌ Format date_facture inconnu: {date_facture}")
                        continue

            print("\n==============================")
            print(f"🧾 Facture #{facture_id}")
            print(f"💰 Montant facture : {montant_facture}")
            print(f"📅 Date facture : {date_facture}")

            if facture_id in used_factures:
                print("⏭️ Facture déjà rapprochée → skip")
                continue

            for mouvement in mouvements:
                mouvement_id = mouvement["id"]

                if mouvement_id in used_mouvements:
                    print(f"⏭️ Mouvement #{mouvement_id} déjà utilisé → skip")
                    continue

                montant_mouvement = Decimal(mouvement["montant"])
                date_mouvement = mouvement["date_operation"]
                # Conversion date_mouvement si string
                if isinstance(date_mouvement, str):
                    try:
                        date_mouvement = datetime.strptime(date_mouvement, "%Y-%m-%d").date()
                    except Exception:
                        try:
                            date_mouvement = datetime.strptime(date_mouvement, "%Y-%m-%dT%H:%M:%S").date()
                        except Exception:
                            print(f"❌ Format date_mouvement inconnu: {date_mouvement}")
                            continue
                libelle = mouvement.get("libelle", "")

                print("\n➡️ Test mouvement")
                print(f"🏦 Mouvement #{mouvement_id}")
                print(f"💰 Montant mouvement : {montant_mouvement}")
                print(f"📅 Date mouvement : {date_mouvement}")
                print(f"📝 Libellé : {libelle}")

                # 1️⃣ Montant
                diff_montant = abs(montant_facture - montant_mouvement)
                if diff_montant > AMOUNT_TOLERANCE:
                    print(f"❌ Montant KO (diff={diff_montant})")
                    continue
                print("✅ Montant OK")

                # 2️⃣ Date
                diff_days = abs((date_facture - date_mouvement).days)
                if diff_days > DATE_TOLERANCE_DAYS:
                    print(f"❌ Date KO (diff={diff_days} jours)")
                    continue
                print("✅ Date OK")

                # 3️⃣ Mode paiement
                mode_paiement = guess_mode_paiement(libelle)

                print("🎯 MATCH TROUVÉ")
                print(f"➡️ Facture {facture_id} ↔ Mouvement {mouvement_id}")

                PaiementsFactures.objects.create(
                    facture_id=facture_id,
                    mouvement_bancaire_id=mouvement_id,
                    montant_paye=montant_mouvement,
                    date_paiement=date_mouvement,
                    mode_paiement=mode_paiement,
                )

                used_factures.add(facture_id)
                used_mouvements.add(mouvement_id)

                inserted.append({
                    "facture_id": facture_id,
                    "mouvement_id": mouvement_id,
                    "montant": float(montant_mouvement),
                    "date_paiement": str(date_mouvement),
                    "mode_paiement": mode_paiement,
                })

                break  # ⛔ une facture = un mouvement

    print("\n🎉 FIN RAPPROCHEMENT")
    print(f"✅ Total paiements créés : {len(inserted)}")

    return {
        "count": len(inserted),
        "inserted": inserted
    }
