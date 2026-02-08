# 📋 Guide des Logs d'Enregistrement Email

## 📍 Localisation des Logs

Les fichiers logs sont situés dans le répertoire `Backend/logs/`:

### Fichiers logs disponibles:

1. **`claris.log`** - Log général Django
   - Tous les événements Django
   - Configurations de l'application
   - Erreurs générales

2. **`email.log`** - Log spécifique email
   - Détails de chaque envoi d'email
   - Statut Azure Communication Services
   - Codes de vérification envoyés
   - Erreurs de connexion SMTP/Azure

3. **`registration.log`** - Log enregistrement utilisateur
   - Étapes de création du compte
   - Validation des données
   - Appels API d'enregistrement
   - Envoi des emails de vérification et bienvenue

## 🚀 Comment tester l'enregistrement avec logs

### Option 1: Test avec affichage en temps réel

```bash
cd Backend

# Terminal 1: Démarrer le serveur Django
python manage.py runserver

# Terminal 2: Suivre les logs en temps réel
python follow_logs.py

# Terminal 3: Lancer le test d'enregistrement
python test_registration_with_logs.py
```

### Option 2: Test simple

```bash
cd Backend
python test_registration_with_logs.py
```

### Option 3: Afficher les logs après test

```bash
cd Backend
python display_logs.py
```

## 🔍 Analyser les logs

### Logs EMAIL:

Cherchez des patterns comme:
- `=== DÉBUT send_validation_email ===` - Début d'envoi code
- `✅ Email de validation envoyé` - Succès
- `❌ Erreur lors de l'envoi` - Erreur

### Logs REGISTRATION:

Cherchez des patterns comme:
- `=== DÉBUT ENREGISTREMENT ===` - Début du processus
- `📧 Envoi email de vérification` - Avant l'envoi
- `✅ Email de vérification envoyé` - Après succès
- `⚠️ Erreur envoi email` - En cas d'erreur

## 🐛 Diagnostic courant

### Problème: "No module named 'azure'"

```bash
pip install azure-communication-email
```

### Problème: ACS_CONNECTION_STRING manquant

Vérifiez le fichier `.env`:
```
AZURE_COMMUNICATION_CONNECTION_STRING=<votre_connection_string>
SENDER_EMAIL=<votre_sender_address>
```

### Problème: Email non reçu

1. Vérifiez `email.log` pour voir l'erreur exacte
2. Vérifiez que le code est envoyé (cherchez "le code est" dans les logs)
3. Vérifiez la configuration SMTP/Azure dans `.env`
4. Vérifiez que l'adresse email est en whitelist (si applicable)

## 📊 Structure des logs

### Exemple de log email réussi:

```
INFO 2025-12-19 15:30:45 email_sender - === DÉBUT send_validation_email ===
INFO 2025-12-19 15:30:45 email_sender - Destinataire: user@example.com, Code: 123456
DEBUG 2025-12-19 15:30:45 email_sender - Connection string trouvée...
DEBUG 2025-12-19 15:30:45 email_sender - ✅ Email client créé
DEBUG 2025-12-19 15:30:46 email_sender - Envoi du message de validation à user@example.com
DEBUG 2025-12-19 15:30:46 email_sender - Code de validation: 123456
INFO 2025-12-19 15:30:47 email_sender - ✅ Email de validation envoyé avec succès. ID: xxx
```

### Exemple de log enregistrement réussi:

```
INFO 2025-12-19 15:30:45 utilisateurs.views - === DÉBUT ENREGISTREMENT ===
INFO 2025-12-19 15:30:45 utilisateurs.views - [ROUTE] /api/register - Données reçues...
INFO 2025-12-19 15:30:46 utilisateurs.views - Entreprise créée avec succès. ID: 123
INFO 2025-12-19 15:30:46 utilisateurs.views - Création de l'utilisateur pour user@example.com
INFO 2025-12-19 15:30:47 utilisateurs.views - 📧 Envoi email de vérification à user@example.com
INFO 2025-12-19 15:30:48 utilisateurs.views - ✅ Email de vérification envoyé avec code: 123456
INFO 2025-12-19 15:30:48 utilisateurs.views - 📧 Envoi email de bienvenue à user@example.com
INFO 2025-12-19 15:30:49 utilisateurs.views - ✅ Email de bienvenue envoyé à user@example.com
INFO 2025-12-19 15:30:49 utilisateurs.views - === FIN ENREGISTREMENT RÉUSSI ===
```

## 🛠️ Commandes utiles

### Voir les dernières lignes d'un log:

```bash
# Windows PowerShell
Get-Content Backend/logs/email.log -Tail 20

# ou
tail -f Backend/logs/email.log
```

### Chercher une erreur spécifique:

```bash
grep -i "error\|exception" Backend/logs/*.log
```

### Récapituler les emails envoyés:

```bash
grep "Email.*envoyé\|sending" Backend/logs/email.log
```

## ⚠️ Notes importantes

1. Les logs sont créés au premier appel (le répertoire `logs/` est créé automatiquement)
2. Tous les niveaux DEBUG et supérieurs sont enregistrés
3. Les logs incluent les stack traces complètes en cas d'erreur (exc_info=True)
4. Les logs tournent automatiquement si le fichier devient trop gros

## 📞 Contacter le support

Si vous rencontrez un problème:
1. Exécutez `python display_logs.py`
2. Cherchez les messages d'erreur rouges
3. Incluez les logs pertinents dans votre rapport de bug
