from django.db import models

# class Entreprises(models.Model):
#     nom = models.CharField(max_length=150, blank=True, null=True)
#     adresse = models.TextField(blank=True, null=True)
#     telephone = models.CharField(max_length=30, blank=True, null=True)
#     email = models.CharField(max_length=150, blank=True, null=True)
#     date_creation = models.DateTimeField(blank=True, null=True)
#     workspace = models.TextField(blank=True, null=True)
#     rib = models.CharField(max_length=34, blank=True, null=True)
#     ice = models.CharField(max_length=15, blank=True, null=True)
#     rc = models.CharField(max_length=20, blank=True, null=True)
#     tp = models.CharField(max_length=15, blank=True, null=True)
#     code_swift = models.CharField(max_length=11, blank=True, null=True)
#     id_fiscale = models.CharField(max_length=20, blank=True, null=True)
    
#     logo = models.TextField(blank=True, null=True)
#     logo_doc_id = models.CharField(max_length=255, blank=True, null=True)
    

#     class Meta:
#         managed = True
#         db_table = 'entreprises'
# from cabinet.models import Cabinet
# from cabinet.models import Cabinet


class Entreprises(models.Model):
    """Table entreprises - Votre table existante avec extensions"""
    STATUT_CHOICES = [
        ('actif', 'Actif'),
        ('en_attente', 'En attente'),
        ('cloture', 'Clôturé'),
        ('suspendu', 'Suspendu'),
    ]
    
    ABONNEMENT_CHOICES = [
        ('standard', 'Standard'),
        ('premium', 'Premium'),
        ('resilie', 'Résilié'),
    ]
    
    # Colonnes existantes
    nom = models.CharField(max_length=255)
    adresse = models.TextField(blank=True, null=True)
    telephone = models.CharField(max_length=20, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    date_creation = models.DateTimeField(auto_now_add=True)
    workspace = models.CharField(max_length=500, blank=True, null=True)
    rib = models.CharField(max_length=50, blank=True, null=True)
    ice = models.CharField(max_length=50, blank=True, null=True)
    rc = models.CharField(max_length=50, blank=True, null=True)
    tp = models.CharField(max_length=50, blank=True, null=True)
    code_swift = models.CharField(max_length=50, blank=True, null=True)
    id_fiscale = models.CharField(max_length=50, blank=True, null=True)
    logo = models.CharField(max_length=500, blank=True, null=True)
    logo_doc_id = models.IntegerField(blank=True, null=True)
    
    # Nouvelles colonnes pour le module Cabinet
    cabinet = models.ForeignKey(
        'cabinet.Cabinet', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='entreprises',
        db_column='cabinet_id'
    )
    type_client = models.CharField(max_length=50, default='client_cabinet')
    abonnement = models.CharField(
        max_length=50, 
        choices=ABONNEMENT_CHOICES, 
        default='standard'
    )
    statut = models.CharField(
        max_length=50, 
        choices=STATUT_CHOICES, 
        default='actif'
    )
    date_echeance = models.DateField(blank=True, null=True)
    secteur = models.CharField(max_length=255, blank=True, null=True)
    
    # Comptes d'attente pour les imputations temporaires
    compte_attente_debiteur = models.CharField(
        max_length=20, 
        blank=True, 
        null=True,
        help_text="Compte d'attente débiteur (classe 34) pour les dépenses temporaires"
    )
    compte_attente_crediteur = models.CharField(
        max_length=20, 
        blank=True, 
        null=True,
        help_text="Compte d'attente créditeur (classe 44) pour les recettes temporaires"
    )
    
    class Meta:
        db_table = 'entreprises'
        managed = True
        
    
    def __str__(self):
        return self.nom

class MandatComptable(models.Model):
    """Demandes de mandat de comptable"""
    entreprise = models.ForeignKey(Entreprises, on_delete=models.CASCADE, related_name='mandats')
    comptable_nom = models.CharField(max_length=255)
    comptable_google_id = models.CharField(max_length=255, blank=True, default='')
    comptable_adresse = models.TextField(blank=True)
    comptable_telephone = models.CharField(max_length=20, blank=True)
    comptable_email = models.EmailField(blank=True)
    # ❌ RETIRER CETTE LIGNE (la colonne n'existe pas dans la DB)
    # cabinet = models.ForeignKey('cabinet.Cabinet', on_delete=models.CASCADE, related_name='mandats_comptables', blank=True, null=True)
    
    statut = models.CharField(
        max_length=50,
        choices=[
            ('en_attente', 'En attente'),
            ('accepte', 'Accepté'),
            ('refuse', 'Refusé'),
            ('annule', 'Annulé'),
        ],
        default='en_attente'
    )
    date_creation = models.DateTimeField(auto_now_add=True)
    date_reponse = models.DateTimeField(blank=True, null=True)
    
    class Meta:
        db_table = 'mandats_comptables'
        managed = True

    def __str__(self):
        return f"{self.comptable_nom} - {self.entreprise.nom}"