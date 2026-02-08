from rest_framework import serializers
from Revision.Journaux.models import JournauxComptables

class JournalSerializer(serializers.ModelSerializer):
    compte_defaut = serializers.SerializerMethodField()
    
    class Meta:
        model = JournauxComptables
        fields = ["id_journal", "code", "libelle", "type_journal", "compte_defaut"]
    
    def get_compte_defaut(self, obj):
        """Retourner les infos du compte par défaut s'il existe"""
        if obj.compte_defaut:
            return {
                "id_categorie": obj.compte_defaut.id_categorie,
                "compte_principal": obj.compte_defaut.compte_principal,
                "libelle_affiche": obj.compte_defaut.libelle_affiche,
            }
        return None
