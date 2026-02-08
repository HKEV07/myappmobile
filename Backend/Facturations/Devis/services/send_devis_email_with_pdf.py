from azure.communication.email import EmailClient
import os
from datetime import datetime

sender_address = os.environ.get("SENDER_EMAIL")

def send_devis_email_with_pdf(to_email: str, client_name: str, devis_data: dict, pdf_content: str, pdf_filename: str):
    """
    Envoyer un devis par email avec PDF en pièce jointe
    """
    connection_string = os.environ.get("AZURE_COMMUNICATION_CONNECTION_STRING")
    if not connection_string:
        raise ValueError("Missing AZURE_COMMUNICATION_CONNECTION_STRING")

    email_client = EmailClient.from_connection_string(connection_string)

    # Extraire les données
    devis_numero = devis_data.get('numero', '')
    devis_date = devis_data.get('date', '')
    montant_ttc = devis_data.get('montant_ttc', 0)
    entreprise_nom = devis_data.get('entreprise_nom', '')
    entreprise_email = devis_data.get('entreprise_email', '')
    entreprise_telephone = devis_data.get('entreprise_telephone', '')
    entreprise_adresse = devis_data.get('entreprise_adresse', '')

    # Formater la date
    if hasattr(devis_date, 'strftime'):
        date_formatted = devis_date.strftime('%d/%m/%Y')
    else:
        try:
            date_formatted = datetime.strptime(str(devis_date), '%Y-%m-%d').strftime('%d/%m/%Y')
        except:
            date_formatted = str(devis_date)

    html_content = f"""
    <!DOCTYPE html>
    <html lang="fr">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Votre Devis {devis_numero}</title>
    </head>
    <body style="margin: 0; padding: 0; background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%); font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;">
        <table width="100%" cellpadding="0" cellspacing="0" style="padding: 50px 20px;">
            <tr>
                <td align="center">
                    <!-- Conteneur principal -->
                    <table width="100%" cellpadding="0" cellspacing="0" style="max-width: 650px; background-color: #ffffff; border-radius: 16px; box-shadow: 0 10px 40px rgba(0, 0, 0, 0.12); overflow: hidden;">
                        
                        <!-- Header avec gradient moderne -->
                        <tr>
                            <td style="background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 50%, #d946ef 100%); padding: 50px 40px; text-align: center; position: relative;">
                                <div style="background: rgba(255,255,255,0.1); border-radius: 12px; padding: 30px; backdrop-filter: blur(10px);">
                                    <div style="background-color: rgba(255,255,255,0.2); width: 80px; height: 80px; border-radius: 50%; margin: 0 auto 20px; display: flex; align-items: center; justify-content: center;">
                                        <span style="font-size: 40px;">📋</span>
                                    </div>
                                    <h1 style="color: #000000; font-size: 32px; font-weight: 700; margin: 0 0 12px 0; letter-spacing: -0.5px;">
                                        Nouveau Devis
                                    </h1>
                                    <div style="background-color: rgba(255,255,255,0.25); display: inline-block; padding: 8px 20px; border-radius: 20px; margin-top: 8px;">
                                        <p style="color: #000000; font-size: 18px; font-weight: 600; margin: 0; letter-spacing: 1px;">
                                            {devis_numero}
                                        </p>
                                    </div>
                                </div>
                            </td>
                        </tr>
                        
                        <!-- Salutation -->
                        <tr>
                            <td style="padding: 45px 40px 30px;">
                                <h2 style="color: #000000; font-size: 24px; font-weight: 600; margin: 0 0 20px 0;">
                                    Bonjour {client_name} 👋
                                </h2>
                                <p style="color: #000000; font-size: 16px; line-height: 1.7; margin: 0 0 16px 0;">
                                    Nous avons le plaisir de vous transmettre votre devis personnalisé. Vous trouverez ci-dessous tous les détails de notre proposition.
                                </p>
                            </td>
                        </tr>
                        
                        <!-- Carte de récapitulatif moderne -->
                        <tr>
                            <td style="padding: 0 40px 35px;">
                                <div style="background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%); border-radius: 12px; padding: 30px; border: 2px solid #e2e8f0; box-shadow: 0 4px 12px rgba(0,0,0,0.05);">
                                    <h3 style="color: #000000; font-size: 18px; font-weight: 700; margin: 0 0 24px 0; display: flex; align-items: center;">
                                        <span style="background: #10b981; color: white; width: 32px; height: 32px; border-radius: 8px; display: inline-flex; align-items: center; justify-content: center; margin-right: 12px; font-size: 16px;">✓</span>
                                        Détails du devis
                                    </h3>
                                    
                                    <table width="100%" cellpadding="0" cellspacing="0">
                                        <tr>
                                            <td style="padding: 16px 20px; background-color: #ffffff; border-radius: 8px; margin-bottom: 10px; border-left: 4px solid #6366f1;">
                                                <div style="display: flex; justify-content: space-between; align-items: center;">
                                                    <div>
                                                        <span style="color: #000000; font-size: 13px; font-weight: 500; text-transform: uppercase; letter-spacing: 0.8px; display: block; margin-bottom: 4px;">Référence</span>
                                                        <span style="color: #000000; font-size: 17px; font-weight: 700;">{devis_numero}</span>
                                                    </div>
                                                    <span style="font-size: 24px;">🔖</span>
                                                </div>
                                            </td>
                                        </tr>
                                        <tr><td style="height: 12px;"></td></tr>
                                        <tr>
                                            <td style="padding: 16px 20px; background-color: #ffffff; border-radius: 8px; margin-bottom: 10px; border-left: 4px solid #8b5cf6;">
                                                <div style="display: flex; justify-content: space-between; align-items: center;">
                                                    <div>
                                                        <span style="color: #000000; font-size: 13px; font-weight: 500; text-transform: uppercase; letter-spacing: 0.8px; display: block; margin-bottom: 4px;">Date d'émission</span>
                                                        <span style="color: #000000; font-size: 17px; font-weight: 700;">{date_formatted}</span>
                                                    </div>
                                                    <span style="font-size: 24px;">📅</span>
                                                </div>
                                            </td>
                                        </tr>
                                        <tr><td style="height: 12px;"></td></tr>
                                        <tr>
                                            <td style="padding: 20px; background: linear-gradient(135deg, #10b981 0%, #059669 100%); border-radius: 8px; box-shadow: 0 4px 12px rgba(16, 185, 129, 0.25);">
                                                <div style="display: flex; justify-content: space-between; align-items: center;">
                                                    <div>
                                                        <span style="color: #000000; font-size: 13px; font-weight: 500; text-transform: uppercase; letter-spacing: 0.8px; display: block; margin-bottom: 4px;">Montant Total TTC</span>
                                                        <span style="color: #000000; font-size: 28px; font-weight: 800;">{montant_ttc:,.2f} €</span>
                                                    </div>
                                                    <span style="font-size: 32px;">💰</span>
                                                </div>
                                            </td>
                                        </tr>
                                    </table>
                                </div>
                            </td>
                        </tr>
                        
                        <!-- Alerte validité -->
                        <tr>
                            <td style="padding: 0 40px 35px;">
                                <div style="background: linear-gradient(135deg, #eff6ff 0%, #dbeafe 100%); border-left: 4px solid #3b82f6; border-radius: 10px; padding: 20px 24px; display: flex; align-items: flex-start;">
                                    <div style="background-color: #3b82f6; color: white; width: 36px; height: 36px; border-radius: 50%; display: flex; align-items: center; justify-content: center; margin-right: 16px; flex-shrink: 0; font-size: 18px;">⏰</div>
                                    <div>
                                        <strong style="color: #000000; font-size: 15px; display: block; margin-bottom: 6px;">Offre valable 30 jours</strong>
                                        <span style="color: #000000; font-size: 14px; line-height: 1.6;">
                                            Ce devis est valable jusqu'au {(datetime.strptime(date_formatted, '%d/%m/%Y') if '/' in date_formatted else datetime.now()).strftime('%d/%m/%Y')}. N'hésitez pas à nous contacter pour toute question.
                                        </span>
                                    </div>
                                </div>
                            </td>
                        </tr>
                        
                        <!-- Bouton CTA -->
                        <tr>
                            <td style="padding: 0 40px 40px; text-align: center;">
                                <a href="#" style="display: inline-block; padding: 16px 40px; background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%); color: white; text-decoration: none; border-radius: 10px; font-weight: 700; font-size: 16px; box-shadow: 0 6px 20px rgba(99, 102, 241, 0.4); transition: all 0.3s ease;">
                                    <span style="margin-right: 8px;">📥</span> Télécharger le devis PDF
                                </a>
                                <p style="color: #000000; font-size: 13px; margin: 16px 0 0 0;">
                                    Cliquez sur le bouton ci-dessus pour obtenir votre devis au format PDF
                                </p>
                            </td>
                        </tr>
                        
                        <!-- Section contact -->
                        <tr>
                            <td style="padding: 0 40px 45px;">
                                <div style="background: linear-gradient(135deg, #fefce8 0%, #fef3c7 100%); border-radius: 12px; padding: 28px; border: 2px solid #fde047;">
                                    <h4 style="color: #000000; font-size: 17px; font-weight: 700; margin: 0 0 18px 0; display: flex; align-items: center;">
                                        <span style="background-color: #fbbf24; color: #78350f; width: 32px; height: 32px; border-radius: 50%; display: inline-flex; align-items: center; justify-content: center; margin-right: 12px; font-size: 16px;">💬</span>
                                        Une question ? Nous sommes là pour vous aider
                                    </h4>
                                    <div style="color: #000000; font-size: 14px; line-height: 1.8;">
                                        <div style="margin-bottom: 10px; display: flex; align-items: center;">
                                            <span style="margin-right: 10px; font-size: 16px;">📧</span>
                                            <strong style="margin-right: 8px; min-width: 80px;">Email :</strong>
                                            <a href="mailto:{entreprise_email}" style="color: #6366f1; text-decoration: none; font-weight: 600;">{entreprise_email}</a>
                                        </div>
                                        <div style="margin-bottom: 10px; display: flex; align-items: center;">
                                            <span style="margin-right: 10px; font-size: 16px;">📞</span>
                                            <strong style="margin-right: 8px; min-width: 80px;">Téléphone :</strong>
                                            <span style="font-weight: 600;">{entreprise_telephone}</span>
                                        </div>
                                        <div style="display: flex; align-items: flex-start;">
                                            <span style="margin-right: 10px; font-size: 16px; margin-top: 2px;">📍</span>
                                            <strong style="margin-right: 8px; min-width: 80px;">Adresse :</strong>
                                            <span style="font-weight: 600; flex: 1;">{entreprise_adresse}</span>
                                        </div>
                                    </div>
                                </div>
                            </td>
                        </tr>
                        
                        <!-- Message de clôture -->
                        <tr>
                            <td style="padding: 0 40px 45px;">
                                <div style="background-color: #f8fafc; border-radius: 10px; padding: 28px; border-top: 3px solid #6366f1;">
                                    <p style="color: #000000; font-size: 15px; line-height: 1.7; margin: 0 0 16px 0;">
                                        Nous vous remercions de l'intérêt que vous portez à nos services. Notre équipe se tient à votre entière disposition pour étudier ensemble ce projet et répondre à toutes vos questions.
                                    </p>
                                    <p style="color: #000000; font-size: 16px; line-height: 1.6; margin: 0; font-weight: 500;">
                                        Cordialement,<br>
                                        <span style="background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; font-weight: 700; font-size: 17px;">L'équipe {entreprise_nom}</span>
                                    </p>
                                </div>
                            </td>
                        </tr>
                        
                        <!-- Footer moderne -->
                        <tr>
                            <td style="background: linear-gradient(135deg, #1e293b 0%, #334155 100%); padding: 35px 40px; text-align: center;">
                                <p style="color: rgba(255,255,255,0.9); font-size: 15px; font-weight: 600; margin: 0 0 12px 0;">
                                    {entreprise_nom}
                                </p>
                                <p style="color: rgba(255,255,255,0.7); font-size: 13px; margin: 0 0 8px 0;">
                                    © {datetime.now().year} Tous droits réservés
                                </p>
                                <p style="color: rgba(255,255,255,0.5); font-size: 12px; margin: 0; line-height: 1.5;">
                                    Cet email a été généré automatiquement.<br>
                                    Pour toute correspondance, veuillez utiliser les coordonnées ci-dessus.
                                </p>
                            </td>
                        </tr>
                    </table>
                    
                    <!-- Espacement final -->
                    <div style="height: 30px;"></div>
                </td>
            </tr>
        </table>
    </body>
    </html>
    """

    plain_text_content = f"""
╔══════════════════════════════════════════════════════════╗
║                   NOUVEAU DEVIS                          ║
║              {devis_numero}                              ║
╚══════════════════════════════════════════════════════════╝

Bonjour {client_name},

Nous avons le plaisir de vous transmettre votre devis personnalisé.
Vous trouverez ci-dessous tous les détails de notre proposition.

┌─────────────────────────────────────────────────────────┐
│  DÉTAILS DU DEVIS                                       │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  🔖 Référence : {devis_numero}                         │
│  📅 Date d'émission : {date_formatted}                 │
│  💰 Montant Total TTC : {montant_ttc:,.2f} €          │
│                                                         │
└─────────────────────────────────────────────────────────┘

⏰ VALIDITÉ DE L'OFFRE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Ce devis est valable 30 jours à compter de sa date d'émission.
N'hésitez pas à nous contacter pour toute question.

💬 UNE QUESTION ? NOUS SOMMES LÀ POUR VOUS AIDER
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📧 Email      : {entreprise_email}
📞 Téléphone  : {entreprise_telephone}
📍 Adresse    : {entreprise_adresse}

───────────────────────────────────────────────────────────

Nous vous remercions de l'intérêt que vous portez à nos services.
Notre équipe se tient à votre entière disposition pour étudier 
ensemble ce projet et répondre à toutes vos questions.

Cordialement,
L'équipe {entreprise_nom}

───────────────────────────────────────────────────────────
{entreprise_nom}
© {datetime.now().year} Tous droits réservés

Cet email a été généré automatiquement.
Pour toute correspondance, veuillez utiliser les coordonnées ci-dessus.
    """

    message = {
        "senderAddress": sender_address,
        "recipients": {
            "to": [{"address": to_email, "displayName": client_name}],
        },
        "content": {
            "subject": f"✨ Votre devis {devis_data.get('numero', '')} - {devis_data.get('entreprise_nom', '')}",
            "html": html_content,
            "plainText": plain_text_content,
        },
        "attachments": [
            {
                "name": pdf_filename,
                "contentType": "application/pdf",
                "contentInBase64": pdf_content
            }
        ]
    }

    poller = email_client.begin_send(message)
    result = poller.result()
    print(f"✅ Email avec PDF envoyé à {to_email} : {result}")
    return result