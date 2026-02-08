import json
from .delete_paiement_facture import delete_paiement_facture
from Tva_operations.services.supprimer_tva_operation import supprimer_tva_operation
from .mettre_facture_en_attente import mettre_facture_en_attente
from .valider_mouvement_bancaire import valider_mouvement_bancaire

def delete_connections( id_pf, societe_id):

    try:
        facture_id, mouvement_bancaire_id = delete_paiement_facture(id_pf)

        if facture_id and mouvement_bancaire_id:
            valider_mouvement_bancaire(mouvement_bancaire_id)
            mettre_facture_en_attente(facture_id)
            supp = supprimer_tva_operation(facture_id, societe_id)
            if supp==True : 
              print(f"Supprime une ligne de la table tva_operations correspondant à un facture_id : {facture_id} et societe_id { societe_id} est : {supp}.")
            print(f"Suppression OK ✅ | Facture: {facture_id}, Mouvement: {mouvement_bancaire_id}")
        else:
            print("⚠️ Aucun paiement trouvé avec cet ID")
        
        return 200
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)