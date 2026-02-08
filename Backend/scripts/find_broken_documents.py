"""
Script: find_broken_documents.py
Parcourt la table DocumentsImportes et vérifie l'existence des blobs référencés.
Pour chaque entrée cassée, affiche des candidats (matching by filename) pour correction manuelle ou automatique.
"""
from azure.storage.blob import BlobServiceClient
import os
import csv
from dotenv import load_dotenv
from core.models.models_tables import DocumentsImportes

load_dotenv()
CONN = os.getenv('CONNECTION_STRING_B')
CONTAINER = os.getenv('CONTAINER_NAME')
STORAGE_PREFIX = f"https://{os.getenv('STORAGE_ACCOUNT_NAME')}.blob.core.windows.net/{CONTAINER}/"


def extract_blob_path(url: str) -> str | None:
    if not url:
        return None
    if url.startswith(STORAGE_PREFIX):
        return url[len(STORAGE_PREFIX):]
    parts = url.split(f"/{CONTAINER}/")
    if len(parts) > 1:
        return parts[1]
    return url


def find_candidates(container_client, filename):
    candidates = []
    for blob in container_client.list_blobs():
        if filename in blob.name:
            candidates.append(blob.name)
            if len(candidates) >= 10:
                break
    return candidates


def main():
    client = BlobServiceClient.from_connection_string(CONN)
    container_client = client.get_container_client(CONTAINER)

    broken = []

    for doc in DocumentsImportes.objects.all():
        if not doc.chemin_stockage:
            continue
        blob_path = extract_blob_path(doc.chemin_stockage)
        if not blob_path:
            broken.append((doc.id_document, doc.nom_fichier, doc.chemin_stockage, 'no_blob_path'))
            continue
        blob_client = container_client.get_blob_client(blob_path)
        try:
            exists = blob_client.exists()
        except Exception as e:
            print('Error checking blob exists for', blob_path, e)
            exists = False
        if not exists:
            candidates = find_candidates(container_client, doc.nom_fichier or '')
            broken.append((doc.id_document, doc.nom_fichier, doc.chemin_stockage, blob_path, candidates))

    # Write report
    out = 'broken_documents_report.csv'
    with open(out, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['id_document','nom_fichier','chemin_stockage','extracted_blob_path','candidates'])
        for row in broken:
            writer.writerow([row[0], row[1], row[2], row[3], '|'.join(row[4]) if len(row) > 4 else ''])

    print(f"Report written to {out}, {len(broken)} broken entries found")


if __name__ == '__main__':
    main()
