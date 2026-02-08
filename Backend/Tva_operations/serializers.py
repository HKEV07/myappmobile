# serializers.py
from rest_framework import serializers
from Tva_operations.models.HistoriqueDeclarations import HistoriqueDeclarations

class HistoriqueDeclarationSerializer(serializers.ModelSerializer):
    class Meta:
        model = HistoriqueDeclarations
        fields = [
            'id', 'nom', 'date_action', 'periode', 'annee',
            'regime', 'societe_id', 'action', 'commentaire', 'utilisateur_id'
        ]
class FactureSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    dateFacture = serializers.DateField()
    journal = serializers.CharField()
    montantHT = serializers.FloatField()
    numeroEcriture = serializers.CharField()
    numeroFacture = serializers.CharField()
    tauxTVA = serializers.CharField()
    tiers = serializers.CharField()
    tva = serializers.FloatField()
    type_op = serializers.CharField()  # collectée / déductible

class GenererFormulaireSerializer(serializers.Serializer):
    declaration_id = serializers.IntegerField()
    factures = FactureSerializer(many=True)