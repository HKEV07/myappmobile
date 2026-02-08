import xml.etree.ElementTree as ET
from xml.dom import minidom
import zipfile
from .factures_to_xml import factures_to_xml
from .afficher_tva_deductible import afficher_tva_deductible  # your

def generate_zip(factures, id_en, annee, mois, xml_filename="declaration_tva.xml", zip_filename="declaration_tva.zip"):
    # Générer XML
    xml_data = factures_to_xml(factures, id_en, annee, mois)
    
    # Sauvegarder le XML
    with open(xml_filename, "wb") as f:
        f.write(xml_data)
    
    # Créer ZIP et y ajouter le XML
    with zipfile.ZipFile(zip_filename, "w", zipfile.ZIP_DEFLATED) as zipf:
        zipf.write(xml_filename)
    
    print(f"✅ Fichier ZIP généré : {zip_filename}")
    return zip_filename
