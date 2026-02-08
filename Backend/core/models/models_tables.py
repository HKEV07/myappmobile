from django.db import models
from Entreprises.models import Entreprises
from Utilisateurs.models import Users

class AmortissementsPrevisionnels(models.Model):
    immobilisation = models.ForeignKey('Immobilisations', models.DO_NOTHING, blank=True, null=True)
    date_echeance = models.DateField(blank=True, null=True)
    montant = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    cumule = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    valeur_nette = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    exercice = models.ForeignKey('Exercices', models.DO_NOTHING, blank=True, null=True)
    statut = models.CharField(max_length=50, blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'amortissements_previsionnels'

class BonsCommande(models.Model):
    numero = models.CharField(unique=True, max_length=50)
    entreprise_id = models.IntegerField()
    client_name = models.CharField(max_length=255)
    client_address = models.TextField(blank=True, null=True)
    client_complement = models.TextField(blank=True, null=True)
    client_postalcode = models.CharField(max_length=20, blank=True, null=True)
    client_city = models.CharField(max_length=100, blank=True, null=True)
    client_country = models.CharField(max_length=50, blank=True, null=True)
    client_ice = models.CharField(max_length=15, blank=True, null=True)
    client_telephone = models.CharField(max_length=20, blank=True, null=True)
    date = models.DateField()
    intitule = models.TextField(blank=True, null=True)
    type = models.CharField(max_length=50, blank=True, null=True)
    reglement = models.CharField(max_length=50, blank=True, null=True)
    remise = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True)
    sous_total_ht = models.DecimalField(max_digits=12, decimal_places=2)
    remise_global = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)
    montant_ht = models.DecimalField(max_digits=12, decimal_places=2)
    montant_ttc = models.DecimalField(max_digits=12, decimal_places=2)
    encaisse = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)
    statut = models.CharField(max_length=50, blank=True, null=True)
    comment = models.TextField(blank=True, null=True)
    from_devis = models.CharField(max_length=50, blank=True, null=True)
    items = models.JSONField()
    entreprise = models.JSONField(blank=True, null=True)
    logo = models.TextField(blank=True, null=True)
    date_creation = models.DateTimeField(blank=True, null=True)
    date_modification = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'bons_commande'

class CategorieGroupe(models.Model):
    id_categorie_groupe = models.AutoField(primary_key=True)
    nom_categorie = models.CharField(max_length=255)
    id_groupe = models.ForeignKey('Groupe', models.DO_NOTHING, db_column='id_groupe')
    id_categorie = models.ForeignKey('PlanComptable', models.DO_NOTHING, db_column='id_categorie')

    class Meta:
        managed = True
        db_table = 'categorie_groupe'

class CategoriesComptables(models.Model):
    nom = models.CharField(max_length=100, blank=True, null=True)
    compte_charge = models.ForeignKey('ComptesComptables', models.DO_NOTHING, blank=True, null=True)
    compte_tva = models.ForeignKey('ComptesComptables', models.DO_NOTHING, related_name='categoriescomptables_compte_tva_set', blank=True, null=True)
    compte_tiers = models.ForeignKey('ComptesComptables', models.DO_NOTHING, related_name='categoriescomptables_compte_tiers_set', blank=True, null=True)
    taux_tva = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'categories_comptables'

class ClientFournisseur(models.Model):
    entreprise = models.ForeignKey(Entreprises, models.DO_NOTHING, blank=True, null=True)
    nom = models.CharField(max_length=150, blank=True, null=True)
    type = models.CharField(max_length=50, blank=True, null=True)
    adresse = models.TextField(blank=True, null=True)
    telephone = models.CharField(max_length=30, blank=True, null=True)
    email = models.CharField(max_length=150, blank=True, null=True)
    ice = models.CharField(max_length=50, blank=True, null=True)
    class Meta:
        managed = True
        db_table = 'client_fournisseur'

class Clients(models.Model):
    nom = models.CharField(max_length=150)
    email = models.CharField(max_length=150)
    telephone = models.CharField(max_length=20, blank=True, null=True)
    adresse = models.TextField(blank=True, null=True)
    societe = models.CharField(max_length=150, blank=True, null=True)
    date_creation = models.DateTimeField(blank=True, null=True)
    date_modification = models.DateTimeField(blank=True, null=True)
    rib = models.CharField(max_length=34, blank=True, null=True)
    ice = models.CharField(max_length=15, blank=True, null=True)
    complement_adresse = models.CharField(max_length=255, blank=True, null=True)
    ville = models.CharField(max_length=100, blank=True, null=True)
    code_postal = models.CharField(max_length=20, blank=True, null=True)
    pays = models.CharField(max_length=100, blank=True, null=True)
    entreprise = models.ForeignKey(Entreprises, models.DO_NOTHING, blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'clients'

class ComptesBancaires(models.Model):
    entreprise = models.ForeignKey(Entreprises, models.DO_NOTHING, blank=True, null=True)
    nom_banque = models.CharField(max_length=150, blank=True, null=True)
    iban = models.CharField(max_length=50, blank=True, null=True)
    # Nouveaux champs (fusionnés depuis Banks)
    devise = models.CharField(max_length=3, default="MAD", blank=True, null=True)
    actif = models.BooleanField(default=True)
    date_creation = models.DateTimeField(auto_now_add=True, blank=True, null=True)
    date_modification = models.DateTimeField(auto_now=True, blank=True, null=True)
    # FK vers le journal bancaire et compte comptable
    journal = models.ForeignKey('JournauxComptables', on_delete=models.SET_NULL, null=True, blank=True)
    compte_banque = models.ForeignKey('PlanComptable', on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        managed = True
        db_table = 'comptes_bancaires'

class ComptesComptables(models.Model):
    numero = models.CharField(unique=True, max_length=10, blank=True, null=True)
    nom = models.CharField(max_length=150, blank=True, null=True)
    type = models.CharField(max_length=50, blank=True, null=True)
    actif = models.BooleanField(blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'comptes_comptables'

class Devis(models.Model):
    numero = models.CharField(max_length=50)
    client_name = models.CharField(max_length=255)
    client_address = models.TextField(blank=True, null=True)
    client_complement = models.TextField(blank=True, null=True)
    client_postalcode = models.CharField(max_length=20, blank=True, null=True)
    client_city = models.CharField(max_length=100, blank=True, null=True)
    client_country = models.CharField(max_length=50, blank=True, null=True)
    date = models.DateField()
    montant_ht = models.DecimalField(max_digits=10, decimal_places=2)
    montant_ttc = models.DecimalField(max_digits=10, decimal_places=2)
    statut = models.CharField(max_length=50, blank=True, null=True)
    items = models.JSONField(blank=True, null=True)
    entreprise = models.JSONField(blank=True, null=True)
    date_creation = models.DateTimeField(blank=True, null=True)
    date_modification = models.DateTimeField(blank=True, null=True)
    type = models.CharField(max_length=50, blank=True, null=True)
    intitule = models.CharField(max_length=255, blank=True, null=True)
    reglement = models.CharField(max_length=100, blank=True, null=True)
    remise = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    sous_total_ht = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    remise_global = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    client_telephone = models.CharField(max_length=20, blank=True, null=True)
    client_ice = models.CharField(max_length=50, blank=True, null=True)
    entreprise_0 = models.ForeignKey(Entreprises, models.DO_NOTHING, db_column='entreprise_id', blank=True, null=True)  # Field renamed because of name conflict.
    logo = models.TextField(blank=True, null=True)
    encaisse = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    pdf_url = models.CharField(max_length=500, blank=True, null=True)
    id_doc = models.IntegerField(blank=True, null=True)
    # Template customization fields
    template_id = models.IntegerField(blank=True, null=True)
    theme = models.CharField(max_length=50, blank=True, null=True)
    primary_color = models.CharField(max_length=7, blank=True, null=True)
    show_tva = models.BooleanField(default=True)
    show_intitule = models.BooleanField(default=True)
    show_due_date = models.BooleanField(default=True)
    show_echance = models.BooleanField(default=True)
    # 🔥 Token d'activation pour lien cabinet invitation
    activation_token = models.CharField(max_length=255, blank=True, null=True, unique=True)
    token_used = models.BooleanField(default=False)  # Pour utilisation unique

    class Meta:
        managed = True
        db_table = 'devis'

class DjangoMigrations(models.Model):
    id = models.BigAutoField(primary_key=True)
    app = models.CharField(max_length=255)
    name = models.CharField(max_length=255)
    applied = models.DateTimeField()

    class Meta:
        managed = True
        db_table = 'django_migrations'

class DocumentsImportes(models.Model):
    id_document = models.AutoField(primary_key=True)
    nom_fichier = models.CharField(max_length=255)
    chemin_stockage = models.CharField(max_length=500, blank=True, null=True)
    date_import = models.DateField(blank=True, null=True)
    utilisateur = models.ForeignKey(Users, models.DO_NOTHING, blank=True, null=True)
    statut_traitement = models.CharField(max_length=50, blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'documents_importes'


class EcrituresComptables(models.Model):
    exercice = models.ForeignKey('Exercices', models.DO_NOTHING, blank=True, null=True)
    journal = models.ForeignKey('JournauxComptables', models.DO_NOTHING, blank=True, null=True)
    date_ecriture = models.DateField(blank=True, null=True)
    libelle = models.CharField(max_length=255, blank=True, null=True)
    status = models.TextField(blank=True, null=True)
    facture_id = models.IntegerField(blank=True, null=True)
    mouvement = models.ForeignKey('MouvementsBancaires', models.DO_NOTHING, blank=True, null=True)
    reference = models.CharField(max_length=100, blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'ecritures_comptables'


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

#     class Meta:
#         managed = True
#         db_table = 'entreprises'


class Exercices(models.Model):
    annee = models.IntegerField(blank=True, null=True)
    date_debut = models.DateField(blank=True, null=True)
    date_fin = models.DateField(blank=True, null=True)
    date_cloture = models.DateField(blank=True, null=True)
    statut = models.CharField(max_length=50, blank=True, null=True)
    entreprise = models.ForeignKey(Entreprises, models.DO_NOTHING, blank=True, null=True)
    libelle = models.CharField(max_length=150)

    class Meta:
        managed = True
        db_table = 'exercices'


class FacturationFacture(models.Model):
    numero = models.CharField(max_length=50)
    client_name = models.CharField(max_length=255)
    client_address = models.TextField(blank=True, null=True)
    client_complement = models.CharField(max_length=255, blank=True, null=True)
    client_postalcode = models.CharField(max_length=20, blank=True, null=True)
    client_city = models.CharField(max_length=100, blank=True, null=True)
    client_country = models.CharField(max_length=100, blank=True, null=True)
    client_ice = models.CharField(max_length=15, blank=True, null=True)
    client_telephone = models.CharField(max_length=20, blank=True, null=True)
    date = models.DateField()
    intitule = models.TextField(blank=True, null=True)
    type = models.CharField(max_length=50, blank=True, null=True)
    reglement = models.CharField(max_length=50, blank=True, null=True)
    remise = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True)
    sous_total_ht = models.DecimalField(max_digits=15, decimal_places=2)
    remise_global = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    montant_ht = models.DecimalField(max_digits=15, decimal_places=2)
    montant_ttc = models.DecimalField(max_digits=15, decimal_places=2)
    statut = models.CharField(max_length=50, blank=True, null=True)
    items = models.JSONField(blank=True, null=True)
    entreprise = models.JSONField(blank=True, null=True)
    entreprise_0 = models.ForeignKey(Entreprises, models.DO_NOTHING, db_column='entreprise_id')  # Field renamed because of name conflict.
    logo = models.TextField(blank=True, null=True)
    date_creation = models.DateTimeField(blank=True, null=True)
    date_modification = models.DateTimeField(blank=True, null=True)
    created_by = models.ForeignKey(Users, models.DO_NOTHING, db_column='created_by', blank=True, null=True)
    devis = models.ForeignKey(Devis, models.DO_NOTHING, blank=True, null=True)
    devis_numero = models.CharField(max_length=50, blank=True, null=True)
    bc = models.ForeignKey(BonsCommande, models.DO_NOTHING, blank=True, null=True)
    bc_numero = models.CharField(max_length=50, blank=True, null=True)
    encaisse = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    id_doc = models.IntegerField(blank=True, null=True)
    # Template customization fields
    template_id = models.IntegerField(blank=True, null=True)
    theme = models.CharField(max_length=50, blank=True, null=True)
    primary_color = models.CharField(max_length=7, blank=True, null=True)
    show_tva = models.BooleanField(default=True)
    show_intitule = models.BooleanField(default=True)
    show_due_date = models.BooleanField(default=True)
    show_echance = models.BooleanField(default=True)

    class Meta:
        managed = True
        db_table = 'facturation_facture'
        unique_together = (('numero', 'entreprise_0'), ('numero', 'entreprise_0'),)


class Factures(models.Model):
    entreprise = models.ForeignKey(Entreprises, models.DO_NOTHING, blank=True, null=True)
    tiers = models.ForeignKey(ClientFournisseur, models.DO_NOTHING, blank=True, null=True)
    categorie_id = models.IntegerField(blank=True, null=True)
    exercice = models.ForeignKey(Exercices, models.DO_NOTHING, blank=True, null=True)
    justificatif_document_id = models.IntegerField(blank=True, null=True)
    type = models.CharField(max_length=50, blank=True, null=True)
    montant_ht = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    montant_tva = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    montant_ttc = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    statut = models.CharField(max_length=50, blank=True, null=True)
    statut_paiement = models.CharField(max_length=50, blank=True, null=True)
    date_facture = models.DateField(blank=True, null=True)
    type_facture = models.TextField(blank=True, null=True)  # This field type is a guess.
    numero_facture = models.CharField(max_length=100, blank=True, null=True)
    client = models.ForeignKey(Users, models.DO_NOTHING, blank=True, null=True)
    date_paiement = models.DateField(blank=True, null=True)
    date_import = models.DateTimeField(blank=True, null=True)
    document_source = models.CharField(max_length=500, blank=True, null=True)
    id_journal = models.IntegerField(blank=True, null=True)
    doc = models.ForeignKey(DocumentsImportes, models.DO_NOTHING, blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'factures'


class Groupe(models.Model):
    id_groupe = models.AutoField(primary_key=True)
    nom_groupe = models.CharField(max_length=255)
    entreprise = models.ForeignKey(Entreprises, models.DO_NOTHING, blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'groupe'
        unique_together = (('nom_groupe', 'entreprise'),)


# class HistoriqueDeclarations(models.Model):
#     tva_declaration_id = models.IntegerField(blank=True, null=True)
#     date_action = models.DateTimeField()
#     utilisateur_id = models.IntegerField()
#     action = models.CharField(max_length=100, blank=True, null=True)
#     commentaire = models.TextField(blank=True, null=True)
#     periode = models.CharField(max_length=50, blank=True, null=True)
#     annee = models.IntegerField(blank=True, null=True)
#     regime = models.CharField(max_length=50, blank=True, null=True)
#     nom = models.CharField(max_length=250, blank=True, null=True)
#     societe_id = models.IntegerField(blank=True, null=True)

#     class Meta:
#         managed = True
#         db_table = 'historique_declarations'


class Immobilisations(models.Model):
    facture = models.ForeignKey(Factures, models.DO_NOTHING, blank=True, null=True)
    libelle = models.CharField(max_length=255, blank=True, null=True)
    classe = models.CharField(max_length=50, blank=True, null=True)
    compte_immobilisation = models.CharField(max_length=50, blank=True, null=True)
    compte_amortissement = models.CharField(max_length=50, blank=True, null=True)
    compte_dotation = models.CharField(max_length=50, blank=True, null=True)
    valeur_origine = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    date_mise_en_service = models.DateField(blank=True, null=True)
    duree = models.IntegerField(blank=True, null=True)
    methode = models.CharField(max_length=50, blank=True, null=True)
    exercice = models.ForeignKey(Exercices, models.DO_NOTHING, blank=True, null=True)
    statut = models.CharField(max_length=50, blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'immobilisations'


class JournauxComptables(models.Model):
    id_journal = models.AutoField(primary_key=True)
    code = models.CharField(max_length=10, blank=True, null=True)
    libelle = models.CharField(max_length=100, blank=True, null=True)
    type_journal = models.CharField(max_length=50, blank=True, null=True)
    # ✅ OBLIGATION: Chaque journal DOIT être rattaché à une entreprise (validation stricte)
    entreprise = models.ForeignKey(Entreprises, models.DO_NOTHING, blank=False, null=True)
    # 📌 Compte par défaut (optionnel) - lié au compte bancaire pour journaux de type BANQUE
    compte_defaut = models.ForeignKey(
        'PlanComptable', 
        models.SET_NULL, 
        blank=True, 
        null=True,
        related_name='journaux_avec_compte_defaut',
        help_text="Compte par défaut associé à ce journal (ex: compte bancaire 514001 pour journal BAN)"
    )

    def clean(self):
        """Valider que les journaux BANQUE ont un compte bancaire 514xxx"""
        from django.core.exceptions import ValidationError
        
        # ✅ VALIDATION OBLIGATOIRE: Chaque journal DOIT être associé à une entreprise
        if not self.entreprise_id:
            raise ValidationError(
                "❌ Un journal comptable DOIT être rattaché à une entreprise (entreprise_id obligatoire)"
            )
        
        if self.type_journal == "BAN":
            if not self.compte_defaut:
                raise ValidationError(
                    "❌ Un compte bancaire (514xxx) est obligatoire pour les journaux de type BANQUE"
                )
            
            # Vérifier que le compte commence par 514
            if not (self.compte_defaut.compte_principal or "").startswith("514"):
                raise ValidationError(
                    f"❌ Pour un journal BANQUE, le compte doit être de type 514xxx (reçu: {self.compte_defaut.compte_principal})"
                )

    def save(self, *args, **kwargs):
        """Valider avant de sauvegarder"""
        self.clean()
        super().save(*args, **kwargs)

    class Meta:
        managed = True
        db_table = 'journaux_comptables'


class LignesEcritures(models.Model):
    id_ecriture = models.ForeignKey(EcrituresComptables, models.DO_NOTHING, db_column='id_ecriture', blank=True, null=True)
    compte_comptable = models.IntegerField(blank=True, null=True)
    libelle_ligne = models.CharField(max_length=255, blank=True, null=True)
    debit = models.DecimalField(max_digits=65535, decimal_places=65535, blank=True, null=True)
    credit = models.DecimalField(max_digits=65535, decimal_places=65535, blank=True, null=True)
    tiers_id = models.IntegerField(blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'lignes_ecritures'


class LignesFactures(models.Model):
    id_ligne = models.AutoField(primary_key=True)
    id_facture = models.ForeignKey(Factures, models.DO_NOTHING, db_column='id_facture')
    description = models.TextField()
    montant_ht = models.DecimalField(max_digits=10, decimal_places=2)
    taux_tva = models.DecimalField(max_digits=5, decimal_places=2)
    montant_tva = models.DecimalField(max_digits=10, decimal_places=2)
    montant_ttc = models.DecimalField(max_digits=10, decimal_places=2)
    compte = models.TextField(blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'lignes_factures'


class MouvementsBancaires(models.Model):
    compte_bancaire = models.ForeignKey(ComptesBancaires, models.DO_NOTHING, blank=True, null=True)
    date_operation = models.DateField(blank=True, null=True)
    montant = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    libelle = models.CharField(max_length=255, blank=True, null=True)
    type_operation = models.CharField(max_length=50, blank=True, null=True)
    id_facture = models.ForeignKey(Entreprises, models.DO_NOTHING, db_column='id_facture', blank=True, null=True)
    sens = models.CharField(max_length=10, blank=True, null=True)
    statut_rapprochement = models.CharField(max_length=50, blank=True, null=True, default='Valide')
    source_import = models.CharField(max_length=20, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    statut_validation = models.CharField(max_length=50, blank=True, null=True)
    categorie = models.CharField(max_length=255, blank=True, null=True)
    ccommentaire = models.CharField(max_length=255, blank=True, null=True)
    entreprise_id = models.IntegerField(blank=True, null=True)
    releve = models.ForeignKey('Releve', models.DO_NOTHING, blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'mouvements_bancaires'


class PaiementsEffectues(models.Model):
    paiement_planifie = models.ForeignKey('PaiementsPlanifies', models.DO_NOTHING, blank=True, null=True)
    devis = models.ForeignKey(Devis, models.DO_NOTHING)
    mode_paiement = models.CharField(max_length=50)
    montant = models.DecimalField(max_digits=15, decimal_places=2)
    numero_paiement = models.CharField(unique=True, max_length=100)
    justificatif = models.TextField(blank=True, null=True)
    notes = models.TextField(blank=True, null=True)
    date_effectue = models.DateField()
    statut = models.CharField(max_length=20, blank=True, null=True, default='effectue')
    cheques = models.JSONField(blank=True, null=True)
    date_creation = models.DateTimeField(blank=True, null=True)
    date_modification = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'paiements_effectues'


class PaiementsEffectuesBc(models.Model):
    paiement_planifie = models.ForeignKey('PaiementsPlanifiesBc', models.DO_NOTHING, blank=True, null=True)
    bc_numero = models.ForeignKey(BonsCommande, models.DO_NOTHING, db_column='bc_numero', to_field='numero')
    mode_paiement = models.CharField(max_length=50)
    montant = models.DecimalField(max_digits=15, decimal_places=2)
    numero_paiement = models.CharField(unique=True, max_length=100)
    justificatif = models.TextField(blank=True, null=True)
    notes = models.TextField(blank=True, null=True)
    date_effectue = models.DateField()
    statut = models.CharField(max_length=20, blank=True, null=True)
    cheques = models.JSONField(blank=True, null=True)
    date_creation = models.DateTimeField(blank=True, null=True)
    date_modification = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'paiements_effectues_bc'


class PaiementsEffectuesFacture(models.Model):
    paiement_planifie = models.ForeignKey('PaiementsPlanifiesFacture', models.DO_NOTHING, blank=True, null=True)
    facture_numero = models.CharField(max_length=50)
    mode_paiement = models.CharField(max_length=50)
    montant = models.DecimalField(max_digits=10, decimal_places=2)
    numero_paiement = models.CharField(unique=True, max_length=100)
    justificatif = models.TextField(blank=True, null=True)
    notes = models.TextField(blank=True, null=True)
    date_effectue = models.DateField()
    statut = models.CharField(max_length=20, blank=True, null=True, default='planifie')
    cheques = models.JSONField(blank=True, null=True, db_comment='DonnÚes JSON des chÞques: [{montant, numero, echeance}]')
    date_creation = models.DateTimeField(blank=True, null=True)
    date_modification = models.DateTimeField(blank=True, null=True)
    entreprise_id = models.IntegerField(blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'paiements_effectues_facture'
        db_table_comment = 'Paiements effectuÚs associÚs aux factures'


class PaiementsFactures(models.Model):
    facture = models.ForeignKey(Factures, models.DO_NOTHING, blank=True, null=True)
    mouvement_bancaire = models.ForeignKey(MouvementsBancaires, models.DO_NOTHING, blank=True, null=True)
    montant_paye = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    date_paiement = models.DateField(blank=True, null=True)
    mode_paiement = models.CharField(max_length=50, blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'paiements_factures'


class PaiementsPlanifies(models.Model):
    devis = models.ForeignKey(Devis, models.DO_NOTHING)
    mode_paiement = models.CharField(max_length=50)
    montant = models.DecimalField(max_digits=15, decimal_places=2)
    numero_paiement = models.CharField(unique=True, max_length=100)
    justificatif = models.TextField(blank=True, null=True)
    notes = models.TextField(blank=True, null=True)
    date_planifiee = models.DateField()
    statut = models.CharField(max_length=20, blank=True, null=True, default='planifie')
    cheques = models.JSONField(blank=True, null=True)
    date_creation = models.DateTimeField(blank=True, null=True)
    date_modification = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'paiements_planifies'


class PaiementsPlanifiesBc(models.Model):
    bc_numero = models.ForeignKey(BonsCommande, models.DO_NOTHING, db_column='bc_numero', to_field='numero')
    mode_paiement = models.CharField(max_length=50)
    montant = models.DecimalField(max_digits=15, decimal_places=2)
    numero_paiement = models.CharField(unique=True, max_length=100)
    justificatif = models.TextField(blank=True, null=True)
    notes = models.TextField(blank=True, null=True)
    date_planifiee = models.DateField()
    statut = models.CharField(max_length=20, blank=True, null=True)
    cheques = models.JSONField(blank=True, null=True)
    date_creation = models.DateTimeField(blank=True, null=True)
    date_modification = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'paiements_planifies_bc'


class PaiementsPlanifiesFacture(models.Model):
    facture_numero = models.CharField(max_length=50)
    mode_paiement = models.CharField(max_length=50)
    montant = models.DecimalField(max_digits=10, decimal_places=2)
    numero_paiement = models.CharField(unique=True, max_length=100)
    justificatif = models.TextField(blank=True, null=True)
    notes = models.TextField(blank=True, null=True)
    date_planifiee = models.DateField()
    statut = models.CharField(max_length=20, blank=True, null=True, default='planifie')
    cheques = models.JSONField(blank=True, null=True, db_comment='Données JSON des chèques: [{montant, numero, echeance}]')
    date_creation = models.DateTimeField(blank=True, null=True)
    date_modification = models.DateTimeField(blank=True, null=True)
    entreprise_id = models.IntegerField(blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'paiements_planifies_facture'
        db_table_comment = 'Paiements planifiés associés aux factures'


class PlanComptable(models.Model):
    id_categorie = models.AutoField(primary_key=True)
    libelle_affiche = models.CharField(max_length=255, blank=True, null=True)
    compte_principal = models.CharField(max_length=20)
    affichage_interface = models.IntegerField(blank=True, null=True)
    classe = models.CharField(max_length=50, blank=True, null=True)
    entreprise = models.ForeignKey(Entreprises, models.DO_NOTHING, blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'plan_comptable'
        
    def to_dict(self):
        return {
            "id": self.id_categorie,
            "intitule": self.libelle_affiche,
            "numero": self.compte_principal,
            "affichage_interface": self.affichage_interface,
            "classe": self.classe,
            "entreprise_id": self.entreprise_id if self.entreprise else None
        }        


class PlanComptableTemplate(models.Model):
    nom_groupe = models.TextField()
    nom_categorie = models.TextField()
    libelle_affiche = models.TextField()
    compte_principal = models.TextField()
    affichage_interface = models.BooleanField(blank=True, null=True)
    classe = models.TextField(blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'plan_comptable_template'


class Releve(models.Model):
    date_init = models.DateField()
    date_end = models.DateField()
    solde_init = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    solde_end = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    document = models.ForeignKey(DocumentsImportes, models.DO_NOTHING, blank=True, null=True)
    compte_bancaire = models.ForeignKey(ComptesBancaires, models.DO_NOTHING, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'releve'


class Tiers(models.Model):
    entreprise = models.ForeignKey(Entreprises, models.DO_NOTHING, blank=True, null=True)
    nom = models.CharField(max_length=150, blank=True, null=True)
    type = models.CharField(max_length=50, blank=True, null=True)
    adresse = models.TextField(blank=True, null=True)
    telephone = models.CharField(max_length=30, blank=True, null=True)
    email = models.CharField(max_length=150, blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'tiers'


# class TvaDeclarationLignes(models.Model):
#     tva_declaration = models.ForeignKey('TvaDeclarations', models.DO_NOTHING)
#     type_op = models.CharField(max_length=20)
#     taux = models.DecimalField(max_digits=5, decimal_places=2)
#     total_ht = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
#     total_tva = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)

#     class Meta:
#         managed = True
#         db_table = 'tva_declaration_lignes'


# class TvaDeclarations(models.Model):
#     societe = models.ForeignKey(Entreprises, models.DO_NOTHING, blank=True, null=True)
#     periode = models.CharField(max_length=2)
#     annee = models.IntegerField()
#     total_ht_collecte = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
#     total_tva_collecte = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
#     total_ht_deductible = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
#     total_tva_deductible = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
#     tva_due = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
#     locked = models.BooleanField(blank=True, null=True)
#     date_creation = models.DateField(blank=True, null=True)

#     class Meta:
#         managed = True
#         db_table = 'tva_declarations'


# class TvaOperations(models.Model):
#     facture = models.ForeignKey(Factures, models.DO_NOTHING, blank=True, null=True)
#     societe_id = models.IntegerField()
#     type_op = models.CharField(max_length=50, blank=True, null=True)
#     montant_ht = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)
#     tva = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)
#     taux = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True)
#     compte_comptable = models.IntegerField(blank=True, null=True)
#     date_op = models.DateField(blank=True, null=True)

#     class Meta:
#         managed = True
#         db_table = 'tva_operations'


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

class Fournisseurs(models.Model):
    entreprise = models.ForeignKey(Entreprises, models.DO_NOTHING, blank=True, null=True)
    nom = models.CharField(max_length=150, blank=True, null=True)
    email = models.CharField(max_length=150, blank=True, null=True)
    telephone = models.CharField(max_length=20, blank=True, null=True)
    adresse = models.TextField(blank=True, null=True)
    complement_adresse = models.TextField(blank=True, null=True)
    ville = models.CharField(max_length=100, blank=True, null=True)
    code_postal = models.CharField(max_length=20, blank=True, null=True)
    pays = models.CharField(max_length=100, blank=True, null=True)
    societe = models.CharField(max_length=150, blank=True, null=True)
    rib = models.CharField(max_length=34, blank=True, null=True)
    ice = models.CharField(max_length=15, blank=True, null=True)
    delai_livraison = models.IntegerField(blank=True, null=True)
    note_qualite = models.DecimalField(max_digits=3, decimal_places=2, blank=True, null=True)
    categorie = models.CharField(max_length=50, blank=True, null=True)
    statut = models.CharField(max_length=50, blank=True, null=True)
    date_creation = models.DateTimeField(blank=True, null=True)
    date_modification = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'fournisseurs'
        
class GsStock(models.Model):
    id_stock = models.AutoField(primary_key=True)
    ref = models.CharField(max_length=50, blank=True, null=True)
    nom = models.CharField(max_length=150, blank=True, null=True)
    type = models.CharField(max_length=50, blank=True, null=True)
    categorie = models.CharField(max_length=50, blank=True, null=True)
    prix_achat_moyen = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    prix_vente_moyen = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    tva = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True)
    stock_actuel = models.IntegerField(blank=True, null=True)
    stock_optimal = models.IntegerField(blank=True, null=True)
    stock_limite = models.IntegerField(blank=True, null=True)
    actif = models.BooleanField(blank=True, null=True)
    id_entreprise = models.IntegerField(blank=True, null=True)
    date_creation = models.DateTimeField(blank=True, null=True)
    date_modification = models.DateTimeField(blank=True, null=True)
    stock_reserve = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'gs_stock'
class GsMouvementsStock(models.Model):
    id_mouvement = models.AutoField(primary_key=True)
    id_stock = models.ForeignKey(GsStock, models.DO_NOTHING, db_column='id_stock', blank=True, null=True)
    type_mouvement = models.CharField(max_length=50, blank=True, null=True)
    quantite = models.IntegerField(blank=True, null=True)
    prix_unitaire = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    montant = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    cout_reel = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)  # ⭐ Coût réel pour les SORTIES
    document = models.CharField(max_length=100, blank=True, null=True)
    origine = models.CharField(max_length=100, blank=True, null=True)
    commentaire = models.TextField(blank=True, null=True)
    date_mouvement = models.DateField(blank=True, null=True)
    id_entreprise = models.IntegerField(blank=True, null=True)
    created_by = models.IntegerField(blank=True, null=True)
    date_creation = models.DateTimeField(blank=True, null=True)
    fournisseur = models.CharField(max_length=150, blank=True, null=True)
    client = models.CharField(max_length=150, blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'gs_mouvements_stock'
class GsReservationsStock(models.Model):
    id_reservation = models.AutoField(primary_key=True)
    id_stock = models.ForeignKey(GsStock, models.DO_NOTHING, db_column='id_stock', blank=True, null=True)
    id_devis = models.IntegerField(blank=True, null=True)
    quantite_reservee = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    statut_reservation = models.CharField(max_length=50, blank=True, null=True)
    date_reservation = models.DateTimeField(blank=True, null=True)
    date_consommation = models.DateTimeField(blank=True, null=True)
    id_entreprise = models.IntegerField(blank=True, null=True)
    created_by = models.IntegerField(blank=True, null=True)
    id_facture = models.IntegerField(blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'gs_reservations_stock'

class DemandePrestation(models.Model):
    """Modèle pour les demandes de prestations des clients"""
    
    STATUS_CHOICES = [
        ('à traiter', 'À traiter'),
        ('en cours', 'En cours'),
        ('complétée', 'Complétée'),
        ('annulée', 'Annulée'),
    ]
    
    entreprise = models.ForeignKey(Entreprises, on_delete=models.CASCADE, related_name='demandes_prestations', blank=True, null=True)
    prestations = models.JSONField(default=list, blank=True, null=True)  # Liste des prestations demandées
    montant_total = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)
    montant_tva = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)
    montant_ttc = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)
    statut = models.CharField(max_length=50, choices=STATUS_CHOICES, default='à traiter')
    notes = models.TextField(blank=True, null=True)
    date_demande = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)
    
    class Meta:
        managed = True
        db_table = 'demandes_prestations'
        verbose_name = 'Demande de prestation'
        verbose_name_plural = 'Demandes de prestations'
    
    def __str__(self):
        return f"Demande {self.id} - {self.entreprise.nom if self.entreprise else 'N/A'} - {self.statut}"


class CommentairePrestation(models.Model):
    """Modèle pour les commentaires sur les demandes de prestations"""
    demande = models.ForeignKey(DemandePrestation, on_delete=models.CASCADE, related_name='commentaires')
    auteur_id = models.IntegerField()  # ID de l'utilisateur (comptable ou client)
    auteur_nom = models.CharField(max_length=255, blank=True)  # Nom de l'auteur
    auteur_type = models.CharField(max_length=20, choices=[('comptable', 'Comptable'), ('client', 'Client')])
    contenu = models.TextField()
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True, null=True, blank=True)
    lu = models.BooleanField(default=False)  # Pour tracker si le message a été lu
    
    class Meta:
        managed = True
        db_table = 'commentaires_prestations'
        verbose_name = 'Commentaire de prestation'
        verbose_name_plural = 'Commentaires de prestations'
        ordering = ['-date_creation']
    
    def __str__(self):
        return f"Commentaire {self.id} - Demande {self.demande_id} - {self.auteur_type}"


class Bank(models.Model):
    """
    Modèle pour stocker les informations des banques configurées
    Alimenté via OCR des relevés bancaires
    """
    nom = models.CharField(max_length=255)
    iban = models.CharField(max_length=34, unique=True)
    devise = models.CharField(max_length=3, default="MAD")
    actif = models.BooleanField(default=True)
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)
    compte_banque = models.ForeignKey('PlanComptable', on_delete=models.SET_NULL, null=True, blank=True)
    entreprise = models.ForeignKey(Entreprises, on_delete=models.CASCADE)
    journal = models.ForeignKey('JournauxComptables', on_delete=models.SET_NULL, null=True, blank=True)
    
    class Meta:
        managed = True
        db_table = 'banks'
        unique_together = ('entreprise', 'iban')
        verbose_name = 'Banque'
        verbose_name_plural = 'Banques'
    
    def __str__(self):
        return f"{self.nom} - {self.iban[:10]}..."
