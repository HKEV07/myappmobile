from io import BytesIO
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image, Preformatted
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm, mm
from reportlab.lib.enums import TA_RIGHT, TA_CENTER, TA_LEFT
from reportlab.pdfgen import canvas
import base64
from datetime import datetime, timedelta
import os

def hex_to_color(hex_color):
    """Convertit une couleur hexadécimale en objet Color de ReportLab"""
    if hex_color.startswith('#'):
        hex_color = hex_color[1:]
    return colors.HexColor(f'#{hex_color}')

def get_theme_colors(primary_color, theme_id):
    """Génère les variations de couleur selon le thème"""
    base = hex_to_color(primary_color)
    
    themes_config = {
        'standard': {
            'header_bg': base,
            'border': colors.HexColor('#e5e7eb'),
            'bg_alt': colors.HexColor('#f9fafb'),
            'table_header': base,
            'icon_color': base,
            'accent': colors.HexColor('#f3f4f6')
        },
        'modern': {
            'header_bg': base,
            'border': colors.HexColor('#e0e7ff'),
            'bg_alt': colors.HexColor('#f5f8ff'),
            'table_header': base,
            'icon_color': base,
            'accent': colors.HexColor('#eef2ff')
        },
        'minimal': {
            'header_bg': colors.HexColor('#1e293b'),
            'border': colors.HexColor('#cbd5e1'),
            'bg_alt': colors.HexColor('#f8fafc'),
            'table_header': colors.HexColor('#475569'),
            'icon_color': colors.HexColor('#64748b'),
            'accent': colors.HexColor('#f1f5f9')
        },
        'professional': {
            'header_bg': colors.HexColor('#0f172a'),
            'border': colors.HexColor('#334155'),
            'bg_alt': colors.HexColor('#f8fafc'),
            'table_header': colors.HexColor('#1e293b'),
            'icon_color': colors.HexColor('#0f172a'),
            'accent': colors.HexColor('#f1f5f9')
        },
        'elegant': {
            'header_bg': base,
            'border': colors.HexColor('#fecdd3'),
            'bg_alt': colors.HexColor('#fef2f2'),
            'table_header': base,
            'icon_color': base,
            'accent': colors.HexColor('#fff1f2')
        },
        'creative': {
            'header_bg': base,
            'border': colors.HexColor('#fef3c7'),
            'bg_alt': colors.HexColor('#fffbeb'),
            'table_header': base,
            'icon_color': base,
            'accent': colors.HexColor('#fefce8')
        }
    }
    
    return themes_config.get(theme_id, themes_config['standard'])

class FooterCanvas(canvas.Canvas):
    """Canvas personnalisé pour ajouter un footer sur chaque page"""
    def __init__(self, *args, **kwargs):
        self.devis_data = kwargs.pop('devis_data', None)
        self.facture_data = kwargs.pop('facture_data', None)
        self.bc_data = kwargs.pop('bc_data', None)
        self.data = self.devis_data or self.facture_data or self.bc_data or {}
        canvas.Canvas.__init__(self, *args, **kwargs)
        self.pages = []

    def showPage(self):
        self.pages.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self.pages)
        for page_dict in self.pages:
            self.__dict__.update(page_dict)
            self.draw_footer()
            canvas.Canvas.showPage(self)
        canvas.Canvas.save(self)

    def draw_icon_with_image(self, x, y, image_path, size=3*mm):
        """Dessine une icône PNG avec fallback"""
        try:
            if not os.path.exists(image_path):
                self.setFillColor(self.icon_color)
                self.circle(x + size / 2, y + size / 2, size / 2, stroke=0, fill=1)
                return
            icon = Image(image_path, width=size, height=size)
            icon.drawOn(self, x, y)
        except Exception as e:
            self.setFillColor(self.icon_color)
            self.circle(x + size / 2, y + size / 2, size / 2, stroke=0, fill=1)

    def draw_footer(self):
        """Footer moderne avec design épuré"""
        if not self.data:
            return

        entreprise = self.data.get('entreprise', {}) if isinstance(self.data, dict) else {}
        
        # Extraction des valeurs avec tous les alias possibles
        entreprise_nom = entreprise.get('nom') or entreprise.get('name') or ''
        entreprise_adresse = entreprise.get('adresse') or entreprise.get('address') or ''
        entreprise_telephone = entreprise.get('telephone') or entreprise.get('phone') or ''
        entreprise_email = entreprise.get('email') or entreprise.get('mail') or ''
        entreprise_site = entreprise.get('workspace') or entreprise.get('site') or \
                         entreprise.get('website') or entreprise.get('site_web') or ''
        entreprise_ice = entreprise.get('ice') or entreprise.get('siret') or ''
        entreprise_rc = entreprise.get('rc') or entreprise.get('rcs') or ''
        entreprise_if = entreprise.get('id_fiscale') or entreprise.get('tva_intracom') or ''
        entreprise_tp = entreprise.get('tp') or ''
        entreprise_rib = entreprise.get('rib') or ''
        entreprise_swift = entreprise.get('code_swift') or ''
        
        # Couleur primaire
        primary_hex = self.data.get('primaryColor') or '#3b82f6'
        try:
            self.icon_color = hex_to_color(primary_hex)
        except:
            self.icon_color = colors.HexColor('#3b82f6')

        # Chemins des icônes
        base_icon_path = os.path.join(os.getcwd(), 'public')
        icon_paths = {
            'Adresse': os.path.join(base_icon_path, 'localisation.png'),
            'Tél': os.path.join(base_icon_path, 'téléphone.png'),
            'Email': os.path.join(base_icon_path, 'email.png'),
            'Site': os.path.join(base_icon_path, 'site.png'),
            'ICE': os.path.join(base_icon_path, 'ICE.png'),
            'RC': os.path.join(base_icon_path, 'RC.png'),
            'IF': os.path.join(base_icon_path, 'ICE.png'),
            'TP': os.path.join(base_icon_path, 'ICE.png'),
            'RIB': os.path.join(base_icon_path, 'ICE.png'),
            'SWIFT': os.path.join(base_icon_path, 'ICE.png'),
        }

        # Dimensions
        page_width = A4[0]
        padding_lr = 1.2 * cm
        usable_width = page_width - 2 * padding_lr
        icon_size = 3 * mm
        icon_gap = 4
        item_gap = 14

        # Bande de couleur moderne en haut du footer
        footer_top = 3.5 * cm
        self.setFillColor(colors.HexColor('#f8fafc'))
        self.rect(padding_lr, footer_top - 0.3*cm, usable_width, 0.3*cm, fill=1, stroke=0)

        # Ligne de séparation élégante
        sep_y = footer_top
        self.setStrokeColor(self.icon_color)
        self.setLineWidth(1.5)
        self.line(padding_lr, sep_y, page_width - padding_lr, sep_y)

        # Construction des listes
        contact_items = []
        if entreprise_adresse:
            contact_items.append(('Adresse', entreprise_adresse))
        if entreprise_telephone:
            contact_items.append(('Tél', entreprise_telephone))
        if entreprise_email:
            contact_items.append(('Email', entreprise_email))
        if entreprise_site:
            contact_items.append(('Site', entreprise_site))

        legal_items = []
        if entreprise_ice:
            legal_items.append(('ICE', f"ICE: {entreprise_ice}"))
        if entreprise_rc:
            legal_items.append(('RC', f"RC: {entreprise_rc}"))
        if entreprise_if:
            legal_items.append(('IF', f"IF: {entreprise_if}"))
        if entreprise_tp:
            legal_items.append(('TP', f"TP: {entreprise_tp}"))
        if entreprise_rib:
            legal_items.append(('RIB', f"RIB: {entreprise_rib}"))
        if entreprise_swift:
            legal_items.append(('SWIFT', f"SWIFT: {entreprise_swift}"))

        if not contact_items and not legal_items:
            return

        def build_lines(items, font_size):
            """Découpe en lignes avec respect de la largeur"""
            self.setFont('Helvetica', font_size)
            lines = []
            current_line = []
            current_w = 0

            for label, texte in items:
                elem_w = icon_size + icon_gap + self.stringWidth(texte, 'Helvetica', font_size)
                added = elem_w if not current_line else (item_gap + elem_w)

                if current_line and (current_w + added) > usable_width:
                    lines.append(current_line)
                    current_line = [(label, texte)]
                    current_w = elem_w
                else:
                    current_line.append((label, texte))
                    current_w += added

            if current_line:
                lines.append(current_line)
            return lines

        contact_lines = build_lines(contact_items, 7.5)
        legal_lines = build_lines(legal_items, 7)

        def draw_line(line_items, font_size, text_color):
            """Dessine une ligne centrée avec icônes"""
            self.setFont('Helvetica', font_size)

            # Calculer largeur totale
            total_w = 0
            for i, (label, texte) in enumerate(line_items):
                elem_w = icon_size + icon_gap + self.stringWidth(texte, 'Helvetica', font_size)
                total_w += elem_w if i == 0 else (item_gap + elem_w)

            # Position de départ centrée
            x = (page_width - total_w) / 2

            # Dessiner chaque élément
            for i, (label, texte) in enumerate(line_items):
                if i > 0:
                    x += item_gap

                # Icône
                icon_path = icon_paths.get(label, icon_paths.get('ICE'))
                icon_y = current_y - 0.5 * mm
                self.draw_icon_with_image(x, icon_y, icon_path, icon_size)
                x += icon_size + icon_gap

                # Texte
                self.setFillColor(text_color)
                self.setFont('Helvetica', font_size)
                self.drawString(x, current_y, texte)
                x += self.stringWidth(texte, 'Helvetica', font_size)

        # Dessin final
        line_height = 0.45 * cm
        current_y = sep_y - 0.5 * cm

        # Lignes de contact
        for line_items in contact_lines:
            draw_line(line_items, 7.5, colors.HexColor('#1e293b'))
            current_y -= line_height

        # Espace
        current_y -= 0.15 * cm

        # Lignes légales
        for line_items in legal_lines:
            draw_line(line_items, 7, colors.HexColor('#64748b'))
            current_y -= 0.4 * cm

def generate_pdf_document(doc_data, doc_type="DEVIS"):
    """
    Fonction unifiée pour générer les PDFs de devis, factures et bons de commande
    
    Args:
        doc_data: Dictionnaire contenant toutes les données du document
        doc_type: Type de document ("DEVIS", "FACTURE", "BON DE COMMANDE")
    
    Returns:
        bytes: Contenu du PDF généré
    """
    print("=" * 80)
    print(f"🎨 GÉNÉRATION PDF - TYPE: {doc_type}")
    print("=" * 80)
    print(f"📊 Thème: {doc_data.get('theme', 'standard')}")
    print(f"🎨 Couleur primaire: {doc_data.get('primaryColor', '#3b82f6')}")
    print(f"📄 Numéro: {doc_data.get('numero', 'XXX')}")
    print(f"💰 Devise: {doc_data.get('currency', 'MAD')}")
    print(f"✅ showTVA: {doc_data.get('showTVA', True)}")
    print(f"✅ showIntitule: {doc_data.get('showIntitule', True)}")
    print(f"✅ showDueDate: {doc_data.get('showDueDate', True)}")
    print(f"✅ showEchance: {doc_data.get('showEchance', True)}")
    print(f"📦 Nombre d'items: {len(doc_data.get('items', []))}")
    print(f"🏢 Entreprise: {doc_data.get('entreprise', {}).get('nom', 'N/A')}")
    print(f"👤 Client: {doc_data.get('client', {}).get('name', 'N/A')}")
    print("=" * 80)
    
    # ✅ INITIALISATION ANTICIPÉE - CRITIQUEMENT IMPORTANT
    # Cette initialisation DOIT être avant toute utilisation de ces variables
    items_data = []
    description_rows = []
    currency = doc_data.get('currency', 'MAD')
    theme_id = doc_data.get('theme', 'standard')
    primary_color = doc_data.get('primaryColor', '#3b82f6')
    theme_colors = get_theme_colors(primary_color, theme_id)

    buffer = BytesIO()
    
    doc = SimpleDocTemplate(
        buffer, 
        pagesize=A4, 
        rightMargin=1.2*cm, 
        leftMargin=1.2*cm, 
        topMargin=1*cm, 
        bottomMargin=3.8*cm
    )
    
    print(f"📐 Marges configurées: 1.2cm (gauche/droite), 1cm (haut), 3.8cm (bas)")
    
    elements = []
    styles = getSampleStyleSheet()
    
    # ========== BANDEAU HEADER COLORÉ ==========
    header_bg_table = Table(
        [[""]],
        colWidths=[18.6*cm],
        rowHeights=[0.4*cm]
    )
    header_bg_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), theme_colors['header_bg']),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
    ]))
    elements.append(header_bg_table)
    elements.append(Spacer(1, 0.2*cm))
    print(f"✅ Bandeau ajouté (largeur: 18.6cm, hauteur: 0.4cm)")
    
    # ========== EN-TÊTE AVEC LOGO ET TITRE ==========
    left_column_content = []
    
    # Logo
    if doc_data.get('logo'):
        try:
            logo = build_logo_image(doc_data['logo'])
            if logo:
                left_column_content.append(logo)
                left_column_content.append(Spacer(1, 0.2*cm))
        except Exception as exc:
            print(f"⚠️ Erreur logo: {exc}")
    
    # Titre du document en grand
    print(f"📝 Création du titre: '{doc_type}' avec couleur {theme_colors['header_bg']}")
    title_style = ParagraphStyle(
        'DocumentTitle',
        parent=styles['Normal'],
        fontSize=28,
        fontName='Helvetica-Bold',
        textColor=theme_colors['header_bg'],
        spaceAfter=5
    )
    left_column_content.append(Paragraph(doc_type, title_style))
    print(f"✅ Titre ajouté (fontSize: 28, fontName: Helvetica-Bold)")
    
    # Formatage des dates
    if isinstance(doc_data['date'], str):
        try:
            date_obj = datetime.strptime(doc_data['date'], '%Y-%m-%d')
            date_formatted = date_obj.strftime('%d/%m/%Y')
        except:
            date_formatted = doc_data['date']
    else:
        date_formatted = doc_data['date'].strftime('%d/%m/%Y')
    
    # Calculer date d'échéance
    reglement = doc_data.get('reglement', '30 jours')
    days = int(''.join(filter(str.isdigit, reglement)) or 30)
    try:
        date_obj = datetime.strptime(doc_data['date'], '%Y-%m-%d') if isinstance(doc_data['date'], str) else doc_data['date']
        echeance_date = date_obj + timedelta(days=days)
        echeance_formatted = echeance_date.strftime('%d/%m/%Y')
    except:
        echeance_formatted = date_formatted
    
    # ========== BLOC INFORMATIONS AVEC DESIGN MODERNE ==========
    info_style = ParagraphStyle(
        'InfoLabel',
        parent=styles['Normal'],
        fontSize=8,
        textColor=colors.HexColor('#64748b'),
        spaceAfter=2
    )
    
    info_value_style = ParagraphStyle(
        'InfoValue',
        parent=styles['Normal'],
        fontSize=10,
        fontName='Helvetica-Bold',
        textColor=colors.HexColor('#1e293b'),
        spaceAfter=8
    )
    
    # Bloc informations à droite
    right_info = []
    
    # Numéro du document dans un encadré
    numero_box_data = [[Paragraph(f"N° {doc_data.get('numero', 'XXX')}", 
                                  ParagraphStyle('NumeroBox', parent=styles['Normal'], 
                                                fontSize=14, fontName='Helvetica-Bold',
                                                textColor=colors.white, alignment=TA_CENTER))]]
    numero_box = Table(numero_box_data, colWidths=[7.6*cm], rowHeights=[0.8*cm])
    numero_box.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), theme_colors['header_bg']),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
    ]))
    right_info.append([numero_box])
    right_info.append([Spacer(1, 0.2*cm)])
    
    # Dates dans des cartes
    if doc_data.get('showDueDate', True):
        right_info.append([Paragraph("DATE D'ÉMISSION", info_style)])
        right_info.append([Paragraph(date_formatted, info_value_style)])
    
    if doc_data.get('showEchance', True):
        right_info.append([Paragraph("DATE D'ÉCHÉANCE", info_style)])
        right_info.append([Paragraph(echeance_formatted, info_value_style)])
    
    right_info_table = Table(right_info, colWidths=[7.6*cm])
    
    header_table = Table([[left_column_content, right_info_table]], colWidths=[11*cm, 7.6*cm])
    header_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('ALIGN', (0, 0), (0, 0), 'LEFT'),
        ('ALIGN', (1, 0), (1, 0), 'RIGHT'),
    ]))
    
    elements.append(header_table)
    elements.append(Spacer(1, 0.4*cm))
    
    # ========== INFORMATIONS CLIENT DANS UNE CARTE ==========
    client_card_title = Paragraph("CLIENT", ParagraphStyle(
        'ClientCardTitle',
        parent=styles['Normal'],
        fontSize=10,
        fontName='Helvetica-Bold',
        textColor=colors.HexColor('#64748b'),
        spaceAfter=8
    ))
    
    client_info = []
    if doc_data['client'].get('name'):
        client_info.append(f"<b>{doc_data['client']['name']}</b>")
    if doc_data['client'].get('address'):
        client_info.append(doc_data['client']['address'])
    if doc_data['client'].get('complement'):
        client_info.append(doc_data['client']['complement'])
    if doc_data['client'].get('postalCode') or doc_data['client'].get('city'):
        ville_str = ""
        if doc_data['client'].get('postalCode'):
            ville_str += f"{doc_data['client']['postalCode']} "
        if doc_data['client'].get('city'):
            ville_str += doc_data['client']['city']
        if ville_str:
            client_info.append(ville_str)
    if doc_data['client'].get('country'):
        client_info.append(doc_data['client']['country'])
    if doc_data['client'].get('telephone'):
        client_info.append(f"<b>Tél:</b> {doc_data['client']['telephone']}")
    if doc_data['client'].get('ice'):
        client_info.append(f"<b>ICE:</b> {doc_data['client']['ice']}")
    
    client_text = "<br/>".join(client_info)
    client_para = Paragraph(client_text, ParagraphStyle(
        'ClientInfo',
        parent=styles['Normal'],
        fontSize=9,
        leading=13,
        textColor=colors.HexColor('#334155')
    ))
    
    client_card = Table([[client_card_title], [client_para]], colWidths=[18.6*cm])
    client_card.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), theme_colors['accent']),
        ('BOX', (0, 0), (-1, -1), 1, theme_colors['border']),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
        ('RIGHTPADDING', (0, 0), (-1, -1), 10),
    ]))
    
    elements.append(client_card)
    elements.append(Spacer(1, 0.3*cm))
    
    # ========== INTITULÉ ==========
    if doc_data.get('showIntitule', True) and doc_data.get('intitule'):
        intitule_style = ParagraphStyle(
            'Intitule',
            parent=styles['Normal'],
            fontSize=12,
            textColor=colors.HexColor('#1e293b'),
            fontName='Helvetica-Bold',
            spaceAfter=8,
            spaceBefore=5
        )
        elements.append(Paragraph(f"OBJET DU {doc_type}", info_style))
        elements.append(Paragraph(doc_data['intitule'], intitule_style))
        elements.append(Spacer(1, 0.4*cm))
    
    # ========== TABLEAU DES ARTICLES MODERNE ==========
    print(f"📊 Création du tableau des articles")
    print(f"   - Couleur header: {theme_colors['table_header']}")
    print(f"   - Couleur alternée: {theme_colors['accent']}")
    print(f"   - Devise: {currency}")
    
    table_items_data = [[
        Paragraph('<b>DÉSIGNATION</b>', ParagraphStyle('TableHeader', parent=styles['Normal'], 
                                                       fontSize=9, textColor=colors.white)),
        Paragraph('<b>QTÉ</b>', ParagraphStyle('TableHeader', parent=styles['Normal'], 
                                               fontSize=9, textColor=colors.white, alignment=TA_CENTER)),
        Paragraph('<b>UNITÉ</b>', ParagraphStyle('TableHeader', parent=styles['Normal'], 
                                                 fontSize=9, textColor=colors.white, alignment=TA_CENTER)),
        Paragraph('<b>P.U. HT</b>', ParagraphStyle('TableHeader', parent=styles['Normal'], 
                                                   fontSize=9, textColor=colors.white, alignment=TA_CENTER)),
        Paragraph('<b>TVA</b>', ParagraphStyle('TableHeader', parent=styles['Normal'], 
                                               fontSize=9, textColor=colors.white, alignment=TA_CENTER)),
        Paragraph('<b>MONTANT HT</b>', ParagraphStyle('TableHeader', parent=styles['Normal'], 
                                                      fontSize=9, textColor=colors.white, alignment=TA_CENTER))
    ]]
    
    for item in doc_data.get('items', []):
        print(f"[DEBUG ITEM] {item}")
        # ✅ LIGNE PRINCIPALE - 6 colonnes (désignation, qté, unité, PU, TVA, montant HT)
        table_items_data.append([
            Paragraph(item.get('designation', ''), ParagraphStyle('ItemDesignation', parent=styles['Normal'], 
                                                                fontSize=9, textColor=colors.HexColor('#1e293b'))),
            Paragraph(str(item.get('quantity', 0)), ParagraphStyle('ItemQty', parent=styles['Normal'], 
                                                                fontSize=9, alignment=TA_CENTER)),
            Paragraph(item.get('unit', 'pcs'), ParagraphStyle('ItemUnit', parent=styles['Normal'], 
                                                        fontSize=9, alignment=TA_CENTER)),
            Paragraph(f"{float(item.get('unitPrice', 0)):.2f} {currency}", ParagraphStyle('ItemPrice', parent=styles['Normal'], 
                                                                                        fontSize=9, alignment=TA_CENTER)),
            Paragraph(f"{float(item.get('tva', 0)):.0f}%" if doc_data.get('showTVA', True) else '-', 
                    ParagraphStyle('ItemTVA', parent=styles['Normal'], fontSize=9, alignment=TA_CENTER)),
            Paragraph(f"{float(item.get('amountHT', 0)):.2f} {currency}", ParagraphStyle('ItemTotal', parent=styles['Normal'], 
                                                                                        fontSize=9, fontName='Helvetica-Bold', 
                                                                                        alignment=TA_CENTER))
        ])
        
        # ✅ LOG CORRIGÉ AVEC UNITÉ
        print(f"- Article ajouté: {item.get('designation', '')} (Qté: {item.get('quantity', 0)}, Unité: {item.get('unit', 'pcs')}, PU: {item.get('unitPrice', 0)}, TVA: {item.get('tva', 0)}%)")
        
        # ✅ DESCRIPTION - Si présente, ajouter une ligne supplémentaire
        description = item.get('description', '')
        if description and str(description).strip():
            desc_style = ParagraphStyle(
                'desc_pre',
                parent=styles['Normal'],
                fontName='Helvetica-Oblique',
                fontSize=8,
                textColor=colors.HexColor('#64748b'),
                leftIndent=10,
                leading=11,
            )
            desc_row_index = len(table_items_data)
            table_items_data.append([
                Preformatted(str(description), desc_style),
                '', '', '', '', ''   # ✅ 6 colonnes vides pour SPAN complet
            ])
            description_rows.append(desc_row_index)
            
            print(f"  📝 Description ajoutée à la ligne {desc_row_index}: {description[:50]}{'...' if len(description) > 50 else ''}")
        
    items_table = Table(table_items_data, colWidths=[6.2*cm, 1.8*cm, 1.5*cm, 2.8*cm, 1.5*cm, 3.3*cm])

    ts = [
        ('BACKGROUND', (0, 0), (-1, 0), theme_colors['table_header']),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
        ('ALIGN', (0, 1), (0, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('TOPPADDING', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
        ('TOPPADDING', (0, 1), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 8),
        ('BACKGROUND', (0, 1), (-1, -1), colors.white),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, theme_colors['accent']]),
        ('GRID', (0, 0), (-1, -1), 0.5, theme_colors['border']),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BOX', (0, 0), (-1, -1), 1.5, theme_colors['table_header']),
    ]

    for r in description_rows:
        ts.append(('SPAN', (0, r), (-1, r)))
        ts.append(('ALIGN', (0, r), (-1, r), 'LEFT'))
        ts.append(('BACKGROUND', (0, r), (-1, r), colors.HexColor('#fafafa')))
        ts.append(('TOPPADDING', (0, r), (-1, r), 6))
        ts.append(('BOTTOMPADDING', (0, r), (-1, r), 6))
        ts.append(('LEFTPADDING', (0, r), (-1, r), 15))

    items_table.setStyle(TableStyle(ts))
    elements.append(items_table)
    print(f"✅ Tableau ajouté avec {len(doc_data.get('items', []))} articles et {len(description_rows)} descriptions")
    
    # ========== SPACER FLEXIBLE POUR POUSSER LA SECTION VERS LE BAS ==========
    bottom_spacer = doc_data.get('bottomSpacer', 3.5*cm)
    elements.append(Spacer(1, bottom_spacer))
    print(f"📐 Spacer flexible ajouté ({bottom_spacer/cm:.1f}cm) pour descendre la section inférieure")
    
    # ========== SECTION INFÉRIEURE : RÉFÉRENCES ET TOTAUX ==========
    # Références bancaires dans une carte
    ref_title = Paragraph("<b>COORDONNÉES BANCAIRES</b>", ParagraphStyle(
        'RefTitle',
        parent=styles['Normal'],
        fontSize=10,
        fontName='Helvetica-Bold',
        textColor=colors.HexColor('#1e293b'),
        spaceAfter=10
    ))
    
    ref_content = []
    if doc_data.get('entreprise', {}).get('rib'):
        ref_content.append([
            Paragraph('<b>RIB</b>', info_style),
            Paragraph(doc_data['entreprise']['rib'], ParagraphStyle('RefValue', parent=styles['Normal'], 
                                                                      fontSize=9, textColor=colors.HexColor('#334155')))
        ])
    if doc_data.get('entreprise', {}).get('code_swift'):
        ref_content.append([
            Paragraph('<b>SWIFT</b>', info_style),
            Paragraph(doc_data['entreprise']['code_swift'], ParagraphStyle('RefValue', parent=styles['Normal'], 
                                                                             fontSize=9, textColor=colors.HexColor('#334155')))
        ])
    
    if not ref_content:
        ref_content.append([Paragraph('Informations bancaires non disponibles', info_style), ''])
    
    ref_table = Table(ref_content, colWidths=[2.5*cm, 6*cm])
    ref_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    
    ref_card = Table([[ref_title], [ref_table]], colWidths=[9*cm])
    ref_card.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), theme_colors['accent']),
        ('BOX', (0, 0), (-1, -1), 1, theme_colors['border']),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
        ('RIGHTPADDING', (0, 0), (-1, -1), 10),
    ]))
    
    # TOTAUX avec design moderne
    totaux_data = []
    remise = float(doc_data.get('remise', 0))
    if remise > 0:
        totaux_data.append([
            Paragraph('Sous-total HT', ParagraphStyle('TotalLabel', parent=styles['Normal'], 
                                                     fontSize=9, textColor=colors.HexColor('#64748b'))),
            Paragraph(f"{float(doc_data.get('sous_total_ht', 0)):.2f} {currency}", ParagraphStyle('TotalValue', parent=styles['Normal'], 
                                                                                             fontSize=9, alignment=TA_RIGHT))
        ])
        totaux_data.append([
            Paragraph(f"Remise ({remise:.0f}%)", ParagraphStyle('TotalLabel', parent=styles['Normal'], 
                                                               fontSize=9, textColor=colors.HexColor('#64748b'))),
            Paragraph(f"- {float(doc_data.get('remise_global', 0)):.2f} {currency}", ParagraphStyle('TotalValue', parent=styles['Normal'], 
                                                                                               fontSize=9, alignment=TA_RIGHT, 
                                                                                               textColor=colors.HexColor('#ef4444')))
        ])
    
    totaux_data.append([
        Paragraph('<b>Total HT</b>', ParagraphStyle('TotalLabel', parent=styles['Normal'], 
                                                   fontSize=10, fontName='Helvetica-Bold', 
                                                   textColor=colors.HexColor('#1e293b'))),
        Paragraph(f"<b>{float(doc_data.get('montant_ht', 0)):.2f} {currency}</b>", ParagraphStyle('TotalValue', parent=styles['Normal'], 
                                                                                             fontSize=10, fontName='Helvetica-Bold', 
                                                                                             alignment=TA_RIGHT))
    ])
    
    if doc_data.get('showTVA', True):
        tva_amount = float(doc_data.get('montant_ttc', 0)) - float(doc_data.get('montant_ht', 0))
        totaux_data.append([
            Paragraph('TVA', ParagraphStyle('TotalLabel', parent=styles['Normal'], 
                                           fontSize=9, textColor=colors.HexColor('#64748b'))),
            Paragraph(f"{tva_amount:.2f} {currency}", ParagraphStyle('TotalValue', parent=styles['Normal'], 
                                                                     fontSize=9, alignment=TA_RIGHT))
        ])
    
    # Ligne du total TTC avec fond coloré
    totaux_data.append([
        Paragraph('<b>TOTAL TTC</b>', ParagraphStyle('TotalFinalLabel', parent=styles['Normal'], 
                                                    fontSize=14, fontName='Helvetica-Bold', 
                                                    textColor=colors.white)),
        Paragraph(f"<b>{float(doc_data.get('montant_ttc', 0)):.2f} {currency}</b>", ParagraphStyle('TotalFinalValue', parent=styles['Normal'], 
                                                                                              fontSize=14, fontName='Helvetica-Bold', 
                                                                                              alignment=TA_RIGHT, textColor=colors.white))
    ])
    
    totaux_table = Table(totaux_data, colWidths=[6*cm, 3.6*cm])
    totaux_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
        ('TOPPADDING', (0, 0), (-1, -2), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -2), 6),
        ('LINEABOVE', (0, -1), (-1, -1), 0, colors.white),
        ('BACKGROUND', (0, -1), (-1, -1), theme_colors['header_bg']),
        ('TOPPADDING', (0, -1), (-1, -1), 8),
        ('BOTTOMPADDING', (0, -1), (-1, -1), 8),
        ('BOX', (0, 0), (-1, -2), 1, theme_colors['border']),
    ]))
    
    bottom_section = Table([[ref_card, totaux_table]], colWidths=[9*cm, 9.6*cm])
    bottom_section.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    elements.append(bottom_section)
    
    # Générer le PDF avec le bon canvas
    canvas_kwargs = {}
    if doc_type == "DEVIS":
        canvas_kwargs['devis_data'] = doc_data
    elif doc_type == "FACTURE":
        canvas_kwargs['facture_data'] = doc_data
    else:  # BON DE COMMANDE
        canvas_kwargs['bc_data'] = doc_data
    
    doc.build(elements, canvasmaker=lambda *args, **kwargs: FooterCanvas(*args, **{**kwargs, **canvas_kwargs}))
    
    pdf_bytes = buffer.getvalue()
    buffer.close()
    
    print(f"✅ PDF généré avec succès!")
    print(f"📦 Taille du PDF: {len(pdf_bytes)} bytes")
    print(f"📄 Type de canvas: {list(canvas_kwargs.keys())}")
    print("=" * 80)
    
    return pdf_bytes


# Fonctions spécifiques pour maintenir la compatibilité avec le code existant
def generate_devis_pdf(devis_data):
    """Génère un PDF de devis avec le style moderne unifié"""
    print("\n🔵 APPEL À generate_devis_pdf()")
    return generate_pdf_document(devis_data, doc_type="DEVIS")


def generate_Facture_pdf(facture_data):
    """Génère un PDF de facture avec le style moderne unifié"""
    print("\n🟢 APPEL À generate_Facture_pdf()")
    return generate_pdf_document(facture_data, doc_type="FACTURE")


def generate_bc_pdf(bc_data):
    """Génère un PDF de bon de commande avec le style moderne unifié"""
    print("\n🟡 APPEL À generate_bc_pdf()")
    return generate_pdf_document(bc_data, doc_type="BON DE COMMANDE")


def build_logo_image(raw_logo):
    """Prépare une image ReportLab à partir du logo fourni"""
    if not raw_logo:
        return None

    if isinstance(raw_logo, str) and raw_logo.startswith(('http://', 'https://')):
        print(f"⚠️ Logo fourni sous forme d'URL, ignoré: {raw_logo[:80]}")
        return None

    if isinstance(raw_logo, str) and ',' in raw_logo:
        raw_logo = raw_logo.split(',', 1)[1]

    try:
        logo_bytes = base64.b64decode(raw_logo)
        logo_buffer = BytesIO(logo_bytes)
        return Image(logo_buffer, width=2.5 * cm, height=2.5 * cm)
    except Exception as exc:
        print(f"⚠️ Échec du décodage du logo base64: {exc}")
        return None