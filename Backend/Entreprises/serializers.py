from rest_framework import serializers
from Entreprises.models import Entreprises
 
class EntrepriseSerializer(serializers.ModelSerializer):
    isOwner = serializers.SerializerMethodField()
 
    class Meta:
        model = Entreprises
        fields = [
            'id',
            'nom',
            'adresse',
            'telephone',
            'email',
            'date_creation',
            'workspace',
            'rib',
            'ice',
            'rc',
            'tp',
            'code_swift',
            'id_fiscale',
            'isOwner',
        ]

    def get_isOwner(self, obj):
        request = self.context.get('request')
        user = getattr(request, 'user', None)

        if not user or not hasattr(user, 'entreprise') or not user.entreprise:
            return False

        return obj.id == user.entreprise.id
 
 