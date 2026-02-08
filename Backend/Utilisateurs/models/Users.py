from django.db import models
from Entreprises.models import Entreprises
# from cabinet.models import Cabinet
# class Users(models.Model):
#     first_name = models.TextField(blank=True, null=True)
#     last_name = models.TextField(blank=True, null=True)
#     email = models.TextField(unique=True, blank=True, null=True)
#     phone = models.TextField(blank=True, null=True)
#     password = models.TextField(blank=True, null=True)
#     company_name = models.TextField(blank=True, null=True)
#     city = models.TextField(blank=True, null=True)
#     created_at = models.DateTimeField(blank=True, null=True)
#     workspace = models.TextField(blank=True, null=True)
#     role = models.TextField(blank=True, null=True)
#     address = models.TextField(blank=True, null=True)
#     entreprise = models.ForeignKey(Entreprises, models.DO_NOTHING, blank=True, null=True)
#     must_change_password = models.BooleanField(blank=True, null=True)

#     class Meta:
#         managed = True
#         db_table = 'users'


class Users(models.Model):
    """Table users - Votre table existante avec extensions"""
    ROLE_CHOICES = [
        ('admin', 'Admin'),
        ('users', 'Utilisateur'),
        ('collab', 'Collaborateur'),
        ('lecture', 'Lecture seule'),
        ('client', 'Client'),
    ]
    
    # Colonnes existantes
    first_name = models.CharField(max_length=100, blank=True, null=True)
    last_name = models.CharField(max_length=100, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    phone = models.CharField(max_length=20, blank=True, null=True)
    password = models.CharField(max_length=255, blank=True, null=True)
    company_name = models.CharField(max_length=255, blank=True, null=True)
    city = models.CharField(max_length=100, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    workspace = models.CharField(max_length=500, blank=True, null=True)
    role = models.CharField(max_length=50, choices=ROLE_CHOICES, default='user')
    address = models.TextField(blank=True, null=True)
    entreprise_id = models.IntegerField(blank=True, null=True)
    must_change_password = models.BooleanField(default=False)
    
    # Nouvelles colonnes pour le module Cabinet
    cabinet = models.ForeignKey(
        'cabinet.Cabinet',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='collaborateurs',
        db_column='cabinet_id'
    )
    fonction = models.CharField(max_length=255, blank=True, null=True)
    actif = models.BooleanField(default=True)
    
    class Meta:
        db_table = 'users'
        managed = True
        
    
    def __str__(self):
        if self.first_name and self.last_name:
            return f"{self.first_name} {self.last_name}"
        return self.email or f"User {self.id}"
    
    @property
    def nom_complet(self):
        """Propriété pour compatibilité avec l'ancien code"""
        return f"{self.first_name or ''} {self.last_name or ''}".strip()
