import xml.etree.ElementTree as ET
from xml.dom import minidom



def factures_to_xml(factures, id_en, annee, periode, identifiant_fiscal="1668594", regime="1"):
    # Racine
    root = ET.Element("DeclarationReleveDeduction")

    # Identification contribuable
    ET.SubElement(root, "identifiantFiscal").text = str(identifiant_fiscal)
    ET.SubElement(root, "annee").text = str(annee)
    ET.SubElement(root, "periode").text = str(periode)
    ET.SubElement(root, "regime").text = str(regime)

    # Conteneur des factures
    releve = ET.SubElement(root, "releveDeductions")

    for idx, facture in enumerate(factures, start=1):
        rd = ET.SubElement(releve, "rd")

        ET.SubElement(rd, "ord").text = str(idx)
        ET.SubElement(rd, "num").text = facture.get("numeroFacture", "")
        ET.SubElement(rd, "des").text = facture.get("journal", "Facture Achat")

        mht = float(facture.get("montantHT", 0))
        tva = float(facture.get("tva", 0))
        ttc = mht + tva

        ET.SubElement(rd, "mht").text = f"{mht:.2f}"
        ET.SubElement(rd, "tva").text = f"{tva:.2f}"
        ET.SubElement(rd, "ttc").text = f"{ttc:.2f}"

        # Infos fournisseur
        refF = ET.SubElement(rd, "refF")
        ET.SubElement(refF, "if").text = "3300624"  # à adapter si nécessaire
        ET.SubElement(refF, "nom").text = facture.get("tiers", "")
        ET.SubElement(refF, "ice").text = "123456789000"  # à adapter si nécessaire

        # Taux TVA et prorata
        ET.SubElement(rd, "tx").text = str(facture.get("tauxTVA", "20.00"))
        ET.SubElement(rd, "prorata").text = "100"  # valeur par défaut

        # Mode paiement
        mp = ET.SubElement(rd, "mp")
        ET.SubElement(mp, "id").text = "1"  # 1 = espèce, à adapter si nécessaire

        # Dates
        ET.SubElement(rd, "dpai").text = facture.get("dateFacture", "")
        ET.SubElement(rd, "dfac").text = facture.get("dateFacture", "")

    # Beautify XML
    xml_str = ET.tostring(root, encoding="utf-8")
    parsed = minidom.parseString(xml_str)
    pretty_xml = parsed.toprettyxml(indent="  ", encoding="utf-8")

    return pretty_xml



