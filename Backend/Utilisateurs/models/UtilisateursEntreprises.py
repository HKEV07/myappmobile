from django.db import models
from cabinet.models import Cabinet
from Utilisateurs.models.Users import Users
from Entreprises.models.Entreprises import Entreprises
# class UtilisateursEntreprises(models.Model):
#     user_id = models.IntegerField()
#     entreprise_id = models.IntegerField()
#     role_local = models.TextField()

#     class Meta:
#         managed = True
#         db_table = 'utilisateurs_entreprises'
#         unique_together = (('user_id', 'entreprise_id', 'role_local'), ('user_id', 'entreprise_id'),)

#     # Méthode pour récupérer les rôles sous forme de liste
#     def get_roles_list(self):
#         # Si role_local contient plusieurs rôles séparés par des virgules
#         return [r.strip() for r in self.role_local.split(',')]



class UtilisateursEntreprises(models.Model):
    """Table utilisateurs_entreprises - Votre table existante"""
    user = models.ForeignKey(
        Users,
        on_delete=models.CASCADE,
        db_column='user_id',
        related_name='entreprises_liees'
    )
    entreprise = models.ForeignKey(
        Entreprises,
        on_delete=models.CASCADE,
        db_column='entreprise_id',
        related_name='utilisateurs_lies'
    )
    role_local = models.CharField(max_length=255)  # Stocke "admin,client" etc.
    
    class Meta:
        db_table = 'utilisateurs_entreprises'
        managed = True
       
        unique_together = (('user_id', 'entreprise_id', 'role_local'), ('user_id', 'entreprise_id'),)

    
    def __str__(self):
        return f"{self.user} - {self.entreprise} ({self.role_local})"
    
    def get_roles_list(self):
        """Retourne la liste des rôles (split par virgule)"""
        if self.role_local:
            return [r.strip() for r in self.role_local.split(',')]
        return []
    
    def has_role(self, role):
        """Vérifie si l'utilisateur a un rôle spécifique"""
        return role in self.get_roles_list()
