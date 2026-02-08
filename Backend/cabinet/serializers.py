"""
Serializers Django REST Framework adaptés à votre structure
"""
from rest_framework import serializers
from django.contrib.auth.hashers import make_password
import secrets
import string
from .models import (
    Cabinet, 
    DossierClient
)
from Entreprises.models.Entreprises import Entreprises as Entreprise
from Utilisateurs.models.Users import Users as User
from Tva_operations.models.TvaDeclarations import TvaDeclarations as TVADeclaration
from Tva_operations.models.HistoriqueDeclarations import HistoriqueDeclarations as HistoriqueDeclaration
from Utilisateurs.models.UtilisateursEntreprises import UtilisateursEntreprises as UtilisateurEntreprises
from utils.email_invitation import send_collaborateur_invitation_email


class CabinetSerializer(serializers.ModelSerializer):
    """Serializer pour Cabinet"""
    entreprises_count = serializers.SerializerMethodField()
    collaborateurs_count = serializers.SerializerMethodField()
    dossiers_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Cabinet
        fields = [
            'id', 'nom', 'email', 'telephone', 'adresse', 'ville',
            'code_postal', 'pays', 'logo', 'actif',
            'entreprises_count', 'collaborateurs_count', 'dossiers_count',
            'date_creation', 'date_modification'
        ]
        read_only_fields = ['date_creation', 'date_modification']
    
    def get_entreprises_count(self, obj):
        return obj.entreprises.filter(statut='actif').count()
    
    def get_collaborateurs_count(self, obj):
        return obj.collaborateurs.filter(actif=True).count()
    
    def get_dossiers_count(self, obj):
        return obj.dossiers.count()


class EntrepriseSerializer(serializers.ModelSerializer):
    """Serializer pour Entreprise (sociétés du cabinet)"""
    cabinet_nom = serializers.CharField(source='cabinet.nom', read_only=True)
    utilisateurs_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Entreprise
        fields = [
            'id', 'nom', 'adresse', 'telephone', 'email', 'workspace',
            'rib', 'ice', 'rc', 'tp', 'code_swift', 'id_fiscale',
            'cabinet', 'cabinet_nom', 'type_client', 'abonnement', 
            'statut', 'date_echeance', 'secteur', 'utilisateurs_count',
            'date_creation'
        ]
        read_only_fields = ['date_creation']
    
    def get_utilisateurs_count(self, obj):
        return obj.utilisateurs_lies.count()


class EntrepriseWithDossierSerializer(serializers.ModelSerializer):
    """Serializer pour Entreprise avec données du Dossier associé"""
    cabinet_nom = serializers.CharField(source='cabinet.nom', read_only=True)
    utilisateurs_count = serializers.SerializerMethodField()
    # Champs du dossier
    periode = serializers.SerializerMethodField()
    type_impot = serializers.SerializerMethodField()
    periodicite_tva = serializers.SerializerMethodField()
    responsable_nom = serializers.SerializerMethodField()
    responsable_email = serializers.SerializerMethodField()
    
    class Meta:
        model = Entreprise
        fields = [
            'id', 'nom', 'adresse', 'telephone', 'email', 'workspace',
            'rib', 'ice', 'rc', 'tp', 'code_swift', 'id_fiscale',
            'cabinet', 'cabinet_nom', 'type_client', 'abonnement', 
            'statut', 'date_echeance', 'secteur', 'utilisateurs_count',
            'date_creation',
            # Champs du dossier
            'periode', 'type_impot', 'periodicite_tva', 'responsable_nom', 'responsable_email'
        ]
        read_only_fields = ['date_creation']
    
    def get_utilisateurs_count(self, obj):
        return obj.utilisateurs_lies.count()
    
    def get_periode(self, obj):
        """Récupère la période du premier dossier"""
        dossier = obj.dossiers.first()
        return dossier.periode if dossier else None
    
    def get_type_impot(self, obj):
        """Récupère le type d'impôt du premier dossier"""
        dossier = obj.dossiers.first()
        return dossier.type_impot if dossier else None
    
    def get_periodicite_tva(self, obj):
        """Récupère la périodicité TVA du premier dossier"""
        dossier = obj.dossiers.first()
        return dossier.periodicite_tva if dossier else None
    
    def get_responsable_nom(self, obj):
        """Récupère le nom du responsable du premier dossier"""
        dossier = obj.dossiers.first()
        if dossier and dossier.responsable:
            return f"{dossier.responsable.first_name} {dossier.responsable.last_name}"
        return None
    
    def get_responsable_email(self, obj):
        """Récupère l'email du responsable du premier dossier"""
        dossier = obj.dossiers.first()
        return dossier.responsable.email if dossier and dossier.responsable else None


class UtilisateurEntrepriseSerializer(serializers.ModelSerializer):
    """Serializer pour les assignations User-Entreprise"""
    entreprise_nom = serializers.CharField(source='entreprise.nom', read_only=True)
    user_nom = serializers.SerializerMethodField()
    roles_list = serializers.SerializerMethodField()
    
    class Meta:
        model = UtilisateurEntreprises
        fields = [
            'id', 'user', 'user_nom', 'entreprise', 
            'entreprise_nom', 'role_local', 'roles_list'
        ]
    
    def get_user_nom(self, obj):
        return obj.user.nom_complet
    
    def get_roles_list(self, obj):
        return obj.get_roles_list()


class UserCollaborateurSerializer(serializers.ModelSerializer):
    """Serializer pour les utilisateurs en tant que collaborateurs"""
    entreprises_assignees = serializers.SerializerMethodField()
    cabinet_nom = serializers.CharField(source='cabinet.nom', read_only=True)
    
    class Meta:
        model = User
        fields = [
            'id', 'first_name', 'last_name', 'email', 'phone',
            'role', 'fonction', 'cabinet', 'cabinet_nom', 'actif',
            'entreprises_assignees', 'created_at'
        ]
        read_only_fields = ['created_at']
    
    def get_entreprises_assignees(self, obj):
        """Récupère toutes les entreprises assignées à ce collaborateur"""
        assignations = UtilisateurEntreprises.objects.filter(user=obj).select_related('entreprise')
        return [
            {
                'entreprise_id': a.entreprise.id,
                'entreprise_nom': a.entreprise.nom,
                'role_local': a.role_local,
                'roles_list': a.get_roles_list()
            }
            for a in assignations
        ]


def generate_temporary_password(length=12):
    """Génère un mot de passe temporaire sécurisé"""
    characters = string.ascii_letters + string.digits + "!@#$%^&*"
    password = ''.join(secrets.choice(characters) for _ in range(length))
    return password


class UserCollaborateurCreateSerializer(serializers.ModelSerializer):
    """Serializer pour créer un collaborateur avec ses assignations"""
    entreprises_assignees = serializers.ListField(
        child=serializers.DictField(),
        write_only=True,
        required=False
    )
    envoyer_email = serializers.BooleanField(write_only=True, required=False, default=False)
    
    class Meta:
        model = User
        fields = [
            'first_name', 'last_name', 'email', 'phone',
            'role', 'fonction', 'cabinet', 'actif',
            'entreprises_assignees', 'envoyer_email'
        ]
    
    def validate_role(self, value):
        """Valider que le rôle est parmi les choix autorisés"""
        allowed_roles = ['admin', 'collab', 'lecture']
        if value not in allowed_roles:
            raise serializers.ValidationError(f"Le rôle doit être l'un de: {', '.join(allowed_roles)}")
        return value
    
    def create(self, validated_data):
        from cabinet.models import DossierClient
        
        entreprises_data = validated_data.pop('entreprises_assignees', [])
        envoyer_email = validated_data.pop('envoyer_email', False)
        
        print("\n" + "="*60)
        print("=== CRÉATION COLLABORATEUR - DEBUG ===")
        print("="*60)
        print(f"Envoyer email: {envoyer_email}")
        print(f"Rôle sélectionné: {validated_data.get('role', 'Non défini')}")
        print(f"Nombre de sociétés assignées: {len(entreprises_data)}")
        
        # Générer un mot de passe temporaire
        temp_password = generate_temporary_password()
        print(f"✅ Mot de passe temporaire généré: {temp_password}")
        
        # Hasher le mot de passe avant de le stocker
        validated_data['password'] = make_password(temp_password)
        validated_data['must_change_password'] = True
        
        # Créer l'utilisateur
        user = User.objects.create(**validated_data)
        print(f"✅ Utilisateur créé: {user.first_name} {user.last_name} (ID: {user.id})")
        print(f"✅ Rôle enregistré: {user.role}")
        print(f"✅ must_change_password: {user.must_change_password}")
        
        # Liste des entreprises assignées pour l'email
        entreprises_noms = []
        
        # ✅ Vérifier si des entreprises sont assignées
        if len(entreprises_data) == 0:
            print("ℹ️ Aucune société assignée à ce collaborateur")
        else:
            # Créer les assignations ET mettre à jour les dossiers
            for entreprise_data in entreprises_data:
                entreprise_id = entreprise_data['entreprise_id']
                role_local = entreprise_data.get('role_local', 'client')
                
                # Créer l'assignation
                UtilisateurEntreprises.objects.create(
                    user=user,
                    entreprise_id=entreprise_id,
                    role_local=role_local
                )
                print(f"✅ Assignation créée: User {user.id} → Entreprise {entreprise_id}")
                
                # Récupérer le nom de l'entreprise pour l'email
                try:
                    entreprise = Entreprise.objects.get(id=entreprise_id)
                    entreprises_noms.append(entreprise.nom)
                except Entreprise.DoesNotExist:
                    pass
                
                # Mise à jour automatique du dossier client
                try:
                    dossiers = DossierClient.objects.filter(
                        entreprise_id=entreprise_id,
                        responsable_id__isnull=True
                    )
                    
                    if dossiers.exists():
                        count_updated = dossiers.update(responsable_id=user.id)
                        print(f"✅ {count_updated} dossier(s) mis à jour pour entreprise {entreprise_id}")
                    else:
                        print(f"ℹ️ Aucun dossier sans responsable pour entreprise {entreprise_id}")
                        
                except Exception as e:
                    print(f"⚠️ Erreur lors de la mise à jour du dossier: {e}")
        
        # Envoyer l'email si demandé
        if envoyer_email:
            try:
                cabinet_name = user.cabinet.nom if user.cabinet else "Cabinet"
                
                send_collaborateur_invitation_email(
                    email=user.email,
                    nom_complet=f"{user.first_name} {user.last_name}",
                    cabinet_name=cabinet_name,
                    temp_password=temp_password,
                    entreprises=entreprises_noms
                )
                print(f"📧 Email d'invitation envoyé à {user.email}")
            except Exception as e:
                print(f"⚠️ Erreur lors de l'envoi de l'email: {e}")
        
        print("="*60 + "\n")
        return user


class DossierClientSerializer(serializers.ModelSerializer):
    """Serializer pour DossierClient"""
    entreprise_nom = serializers.CharField(source='entreprise.nom', read_only=True)
    entreprise_email = serializers.EmailField(source='entreprise.email', read_only=True)
    responsable_nom = serializers.SerializerMethodField()
    responsable_email = serializers.SerializerMethodField()  
    cabinet_nom = serializers.CharField(source='cabinet.nom', read_only=True)
    
    class Meta:
        model = DossierClient
        fields = [
            'id', 'cabinet', 'cabinet_nom', 'entreprise', 'entreprise_nom',
            'entreprise_email', 'responsable', 'responsable_nom', 'responsable_email',
            'periode', 'exercice_debut', 'exercice_fin', 'type_impot', 'periodicite_tva',
            'date_creation', 'date_modification'
        ]
        read_only_fields = ['date_creation', 'date_modification']
    
    def get_responsable_nom(self, obj):
        try:
            if obj.responsable:
                first_name = obj.responsable.first_name or ""
                last_name = obj.responsable.last_name or ""
                full_name = f"{first_name} {last_name}".strip()
                return full_name if full_name else None
            return None
        except Exception as e:
            print(f"⚠️ Erreur get_responsable_nom pour dossier {obj.id}: {e}")
            return None

    def get_responsable_email(self, obj):
        try:
            if obj.responsable:
                return obj.responsable.email
            return None
        except Exception as e:
            print(f"⚠️ Erreur get_responsable_email pour dossier {obj.id}: {e}")
            return None


class TVADeclarationSerializer(serializers.ModelSerializer):
    """Serializer pour TVADeclaration (lecture seule)"""
    entreprise_nom = serializers.SerializerMethodField()
    
    class Meta:
        model = TVADeclaration
        fields = [
            'id', 'societe_id', 'entreprise_nom', 'periode', 'annee',
            'total_ht_collecte', 'total_tva_collecte',
            'total_ht_deductible', 'total_tva_deductible',
            'tva_due', 'locked', 'date_creation'
        ]
    
    def get_entreprise_nom(self, obj):
        try:
            entreprise = Entreprise.objects.get(id=obj.societe_id)
            return entreprise.nom
        except Entreprise.DoesNotExist:
            return f"ID {obj.societe_id}"


class HistoriqueDeclarationSerializer(serializers.ModelSerializer):
    """Serializer pour HistoriqueDeclaration (lecture seule)"""
    utilisateur_nom = serializers.SerializerMethodField()
    societe_nom = serializers.SerializerMethodField()
    
    class Meta:
        model = HistoriqueDeclaration
        fields = [
            'id', 'tva_declaration_id', 'date_action', 'utilisateur_id',
            'utilisateur_nom', 'action', 'commentaire', 'periode',
            'annee', 'regime', 'nom', 'societe_id', 'societe_nom'
        ]
    
    def get_utilisateur_nom(self, obj):
        try:
            user = User.objects.get(id=obj.utilisateur_id)
            return user.nom_complet
        except User.DoesNotExist:
            return f"ID {obj.utilisateur_id}"
    
    def get_societe_nom(self, obj):
        if obj.societe_id:
            try:
                entreprise = Entreprise.objects.get(id=obj.societe_id)
                return entreprise.nom
            except Entreprise.DoesNotExist:
                return f"ID {obj.societe_id}"
        return None


class DashboardStatsSerializer(serializers.Serializer):
    """Statistiques pour le dashboard"""
    total_entreprises = serializers.IntegerField()
    entreprises_actives = serializers.IntegerField()
    total_collaborateurs = serializers.IntegerField()
    total_dossiers = serializers.IntegerField()
    dossiers_is = serializers.IntegerField()
    dossiers_ir = serializers.IntegerField()
    tva_mensuelle = serializers.IntegerField()
    tva_trimestrielle = serializers.IntegerField()
    declarations_tva = serializers.IntegerField()
    user_role = serializers.CharField(required=False)


class EntrepriseSimpleSerializer(serializers.ModelSerializer):
    """Serializer simplifié pour les listes déroulantes"""
    class Meta:
        model = Entreprise
        fields = ['id', 'nom', 'email']
        

class UserCollaborateurUpdateSerializer(serializers.ModelSerializer):
    """Serializer pour mettre à jour un collaborateur"""
    entreprises_assignees = serializers.ListField(
        child=serializers.DictField(),
        write_only=True,
        required=False
    )
    
    class Meta:
        model = User
        fields = [
            'first_name', 'last_name', 'email', 'phone',
            'role', 'fonction', 'actif', 'entreprises_assignees'
        ]
    
    def validate_role(self, value):
        """Valider que le rôle est parmi les choix autorisés"""
        allowed_roles = ['admin', 'collab', 'lecture']
        if value not in allowed_roles:
            raise serializers.ValidationError(f"Le rôle doit être l'un de: {', '.join(allowed_roles)}")
        return value
    
    def update(self, instance, validated_data):
        from cabinet.models import DossierClient
        
        entreprises_data = validated_data.pop('entreprises_assignees', None)
        
        print("\n" + "="*60)
        print("=== MISE À JOUR COLLABORATEUR - DEBUG ===")
        print("="*60)
        print(f"Collaborateur ID: {instance.id}")
        print(f"Rôle modifié: {validated_data.get('role', instance.role)}")
        print(f"Entreprises data reçues: {entreprises_data}")  # ✅ AJOUT DEBUG
        
        # Mettre à jour les champs de l'utilisateur
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        
        print(f"✅ Informations mises à jour")
        
        # ✅ CORRECTION: Mettre à jour les assignations même si la liste est vide
        if entreprises_data is not None:
            # Supprimer les anciennes assignations
            UtilisateurEntreprises.objects.filter(user=instance).delete()
            print(f"✅ Anciennes assignations supprimées")
            
            # ✅ NOUVEAU: Vérifier si la liste n'est pas vide avant de créer
            if len(entreprises_data) > 0:
                # Créer les nouvelles assignations
                for entreprise_data in entreprises_data:
                    entreprise_id = entreprise_data['entreprise_id']
                    role_local = entreprise_data.get('role_local', 'Admin,Comptables')
                    
                    UtilisateurEntreprises.objects.create(
                        user=instance,
                        entreprise_id=entreprise_id,
                        role_local=role_local
                    )
                    print(f"✅ Nouvelle assignation: User {instance.id} → Entreprise {entreprise_id}")
                    
                    # Mettre à jour les dossiers si nécessaire
                    try:
                        dossiers = DossierClient.objects.filter(
                            entreprise_id=entreprise_id,
                            responsable_id__isnull=True
                        )
                        
                        if dossiers.exists():
                            count_updated = dossiers.update(responsable_id=instance.id)
                            print(f"✅ {count_updated} dossier(s) mis à jour pour entreprise {entreprise_id}")
                    except Exception as e:
                        print(f"⚠️ Erreur lors de la mise à jour du dossier: {e}")
            else:
                print("ℹ️ Aucune société à assigner")
        
        print("="*60 + "\n")
        return instance