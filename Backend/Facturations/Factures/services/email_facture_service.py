from azure.communication.email import EmailClient
import os
from datetime import datetime

sender_address = os.environ.get("SENDER_EMAIL")

def send_facture_email_with_pdf(to_email: str, client_name: str, facture_data: dict, pdf_content: str, pdf_filename: str):
    """
    Envoyer une Facture par email avec PDF en pièce jointe
    - to_email: adresse destinataire
    - client_name: nom du client (affiché)
    - facture_data: dict contenant au moins 'numero', 'date', 'montant_ttc' et 'entreprise'
    - pdf_content: base64 du pdf
    - pdf_filename: nom du fichier attaché
    """
    connection_string = os.environ.get("AZURE_COMMUNICATION_CONNECTION_STRING")
    if not connection_string:
        raise ValueError("Missing AZURE_COMMUNICATION_CONNECTION_STRING")

    email_client = EmailClient.from_connection_string(connection_string)

    facture_num = facture_data.get('numero', '')
    facture_date = facture_data.get('date', '')
    montant_ttc = facture_data.get('montant_ttc', 0)
    entreprise = facture_data.get('entreprise', {}) or {}
    entreprise_nom = entreprise.get('company_name') or entreprise.get('nom', '')
    entreprise_email = entreprise.get('email', '')
    entreprise_tel = entreprise.get('phone') or entreprise.get('telephone', '')
    entreprise_adresse = entreprise.get('address') or entreprise.get('adresse', '')

    # Formater date
    if hasattr(facture_date, 'strftime'):
        date_formatted = facture_date.strftime('%d/%m/%Y')
    else:
        try:
            from datetime import datetime as _dt
            date_formatted = _dt.strptime(str(facture_date), '%Y-%m-%d').strftime('%d/%m/%Y')
        except:
            date_formatted = str(facture_date)

    html_content = f"""
    <html>
      <body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Arial; color:#111;">
        <h2>Facture {facture_num}</h2>
        <p>Bonjour {client_name},</p>
        <p>Veuillez trouver ci-joint votre facture <strong>{facture_num}</strong> émise le <strong>{date_formatted}</strong>.</p>

        <table style="margin-top:12px; padding:8px; border:1px solid #e6e6e6; width:100%; max-width:600px;">
          <tr><td style="padding:8px;"><strong>Référence</strong></td><td style="padding:8px;">{facture_num}</td></tr>
          <tr><td style="padding:8px;"><strong>Date</strong></td><td style="padding:8px;">{date_formatted}</td></tr>
          <tr><td style="padding:8px;"><strong>Montant TTC</strong></td><td style="padding:8px;">{montant_ttc:,.2f} {facture_data.get('currency','MAD')}</td></tr>
        </table>

        <p style="margin-top:18px;">Pour toute question concernant cette facture, vous pouvez répondre à cet email ou nous contacter au <strong>{entreprise_tel}</strong>.</p>

        <p>Cordialement,<br/>{entreprise_nom}</p>
      </body>
    </html>
    """

    plain_text_content = (
        f"Facture {facture_num}\n\n"
        f"Bonjour {client_name},\n\n"
        f"Veuillez trouver ci-joint votre facture {facture_num} émise le {date_formatted}.\n"
        f"Montant TTC: {montant_ttc:,.2f} {facture_data.get('currency','MAD')}\n\n"
        f"Contact: {entreprise_tel} - {entreprise_email}\n\n"
        f"Cordialement,\n{entreprise_nom}"
    )

    message = {
        "senderAddress": sender_address,
        "recipients": {"to": [{"address": to_email, "displayName": client_name}]},
        "content": {
            "subject": f"Votre Facture {facture_num} - {entreprise_nom}",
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
    return result