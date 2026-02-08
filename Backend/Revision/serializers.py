"""
Serializers pour le rapprochement bancaire
"""
from rest_framework import serializers
from .models import RapprochementBancaire, RapprochementMouvement


class RapprochementMouvementSerializer(serializers.ModelSerializer):
    """Serializer pour les mouvements d'un rapprochement"""
    
    mouvement_detail = serializers.SerializerMethodField()
    
    class Meta:
        model = RapprochementMouvement
        fields = [
            'id',
            'mouvement',
            'mouvement_detail',
            'rapproché',
            'date_rapprochement',
            'montant',
            'type_operation',
        ]
    
    def get_mouvement_detail(self, obj):
        """Retourne les détails du mouvement"""
        mouvement = obj.mouvement
        return {
            'id': mouvement.id,
            'date': mouvement.date_operation,  # ✅ Utiliser le bon champ
            'libelle': mouvement.libelle,
            'montant': float(mouvement.montant or 0),
            'sens': mouvement.sens,
        }


class RapprochementBancaireSerializer(serializers.ModelSerializer):
    """Serializer pour les rapprochements bancaires"""
    
    mouvements = RapprochementMouvementSerializer(many=True, read_only=True)
    can_validate = serializers.SerializerMethodField()
    compte = serializers.SerializerMethodField()
    
    class Meta:
        model = RapprochementBancaire
        fields = [
            'id',
            'entreprise',
            'compte_bancaire',
            'compte',
            'date_debut',
            'date_fin',
            'solde_debut',
            'solde_fin_saisi',
            'solde_fin_calcule',
            'ecart',
            'statut',
            'mouvements_rapproches_count',
            'mouvements_non_rapproches_count',
            'total_mouvements_rapproches',
            'date_creation',
            'date_modification',
            'date_validation',
            'utilisateur_creation',
            'utilisateur_validation',
            'mouvements',
            'can_validate',
        ]
        read_only_fields = [
            'id',
            'date_creation',
            'date_modification',
            'date_validation',
            'utilisateur_validation',
            'mouvements_rapproches_count',
            'mouvements_non_rapproches_count',
            'total_mouvements_rapproches',
            'solde_fin_calcule',
            'ecart',
        ]
    
    def get_can_validate(self, obj):
        """Indique si le rapprochement peut être validé"""
        return obj.can_validate()
    
    def get_compte(self, obj):
        """Retourne les détails du compte bancaire"""
        if not obj.compte_bancaire:
            return None
        compte = obj.compte_bancaire
        return {
            'id': compte.id,
            'nom_banque': compte.nom_banque,
            'iban': compte.iban,
            'solde_fin': float(compte.solde_fin or 0) if hasattr(compte, 'solde_fin') else 0,
        }
