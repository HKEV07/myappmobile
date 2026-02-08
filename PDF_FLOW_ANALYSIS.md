# PDF Flow Analysis - Devis & Factures

## How PDFs are Saved

### Devis PDFs:

1. When a devis is created/updated, a background task generates the PDF
2. PDF is uploaded to Azure Blob Storage via `storage_file()`
3. The path is saved in two places:
   - `Devis.pdf_url` = blob path (e.g., "UserName/devis/DEVIS_001.pdf")
   - `Devis.id_doc` = ID in `DocumentsImportes` table

### Facture PDFs:

1. When a facture is created, a background task generates the PDF
2. PDF is uploaded to Azure Blob Storage
3. The path is saved:
   - `FacturationFacture.pdf_url` = blob path
   - `FacturationFacture.id_doc` = ID in `DocumentsImportes` table

## How PDFs are Retrieved

### Backend Endpoints:

#### 1. Individual Devis PDF: `/Facturations/Devis/<id>/get_pdf/`

- ✅ Checks `devis.pdf_url` first
- ✅ Falls back to `documents_importes` via `id_doc`
- ✅ Generates Azure SAS token for secure access
- ❌ Has `@csrf_protect` decorator causing 404 errors from React Native

#### 2. Batch Devis PDFs: `/Facturations/Devis/get_pdf_urls/`

- ❌ **PROBLEM**: Looks for `FacturationFacture` created from devis
- This only works if devis was converted to facture
- Most devis won't have factures yet
- ❌ Also has `@csrf_protect`

#### 3. Individual Facture PDF: `/Facturations/Factures/<id>/pdf/`

- ❌ Returns plain `chemin_stockage` without SAS token
- Won't work from mobile app (no authentication)

#### 4. Batch Facture PDFs: `/Facturations/Factures/pdf_urls/`

- ✅ Checks `id_doc` → `documents_importes.chemin_stockage`
- ✅ Generates Azure SAS tokens
- ❌ Has `@csrf_protect`

## The CSRF Problem

All PDF endpoints have `@csrf_protect` decorator:

- This requires CSRF token in request headers
- React Native can't extract CSRF from cookies
- Results in 404 or 403 errors

## Current App Implementation

The app uses:

- `FactureService.getPdfUrl()` → calls batch endpoint `/pdf_urls/`
- `DevisService.getPdfUrl()` → calls batch endpoint `/get_pdf_urls/`

## The Solution (Without Backend Changes)

The real issue is likely:

1. **Authentication**: Check if session cookies are being sent properly
2. **CSRF**: GET requests shouldn't require CSRF but Django is enforcing it
3. **Empty Data**: Devis might not have PDFs generated yet

## Next Steps

1. Check backend logs when PDF endpoint is called
2. Verify the devis actually has `pdf_url` or `id_doc` set
3. Check if Azure Blob exists at that path
4. Consider removing `@csrf_protect` from GET endpoints (backend change needed)
