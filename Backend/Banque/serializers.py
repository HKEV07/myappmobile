from rest_framework import serializers
from core.models.models_tables import ComptesBancaires, Releve


class ComptesBancairesSerializer(serializers.ModelSerializer):
    banque = serializers.CharField(source='nom_banque', read_only=True)
    solde_fin = serializers.SerializerMethodField(read_only=True)
    
    class Meta:
        model = ComptesBancaires
        fields = [
            'id', 
            'entreprise', 
            'banque', 
            'nom_banque', 
            'iban',
            'devise',
            'actif',
            'date_creation',
            'date_modification',
            'solde_fin',
        ]
    
    def get_solde_fin(self, obj):
        """Récupère le solde du dernier relevé associé au compte"""
        releve = Releve.objects.filter(
            compte_bancaire_id=obj.id
        ).order_by('-date_end').first()
        
        if releve:
            return float(releve.solde_end) if releve.solde_end else 0
        return 0
