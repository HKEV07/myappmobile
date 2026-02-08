import { API_BASE_URL } from '../config';
import AsyncStorage from '@react-native-async-storage/async-storage';

export interface AchatItem {
    id: string;
    numero_facture: string;
    fournisseur: string;
    date: string;
    montant_ht?: number;
    montant_ttc: number;
    statut?: string;
    pdf_url?: string;
    // Raw/alternate fields from backend
    libelle?: string;
    montant?: number;
    status?: string;
    url?: string;
}

export interface AchatListResponse {
    status: string;
    factures: AchatItem[];
    urls: string[];
    count: number;
    message?: string;
}

export const AchatService = {
    async getAchats(entrepriseId: string): Promise<AchatItem[]> {
        console.log('🔍 [AchatService] Fetching achats for entreprise:', entrepriseId);
        
        // Get CSRF token from storage
        const csrfToken = await AsyncStorage.getItem('csrftoken');
        
        const headers: HeadersInit = {
            'Content-Type': 'application/json',
            // Help Django CSRF checks on some deployments
            'Origin': API_BASE_URL,
            'Referer': API_BASE_URL,
        };
        
        if (csrfToken) {
            headers['X-CSRFToken'] = csrfToken;
        }
        
        const response = await fetch(
            `${API_BASE_URL}/Achats/get_achats/?entreprise_id=${entrepriseId}`,
            {
                method: 'GET',
                credentials: 'include',
                headers,
            }
        );

        if (!response.ok) {
            let errorMessage = 'Erreur lors du chargement des achats';
            try {
                const errorData = await response.json();
                errorMessage = errorData?.error || errorMessage;
            } catch {
                // ignore
            }
            console.error('❌ [AchatService] Error:', errorMessage);
            throw new Error(errorMessage);
        }

        const data = await response.json();
        console.log('📦 [AchatService] Response:', { status: data.status, count: data.factures?.length });
        
        // Backend returns {factures: [], status: 'success'}
        if (!data.factures || !Array.isArray(data.factures)) {
            throw new Error(data.message || 'Réponse invalide du serveur');
        }

        // Normalize backend fields to match frontend expectations
        return data.factures.map((raw: any) => ({
            id: String(raw.id ?? raw.facture_id ?? ''),
            numero_facture: raw.numero_facture ?? raw.libelle ?? raw.numero ?? '',
            fournisseur: raw.fournisseur ?? raw.tiers__nom ?? '',
            date: raw.date ?? raw.date_facture ?? '',
            montant_ttc: Number(raw.montant_ttc ?? raw.montant ?? 0),
            montant_ht: raw.montant_ht ?? raw.ht,
            statut: raw.statut ?? raw.status ?? '',
            pdf_url: raw.pdf_url ?? raw.url ?? undefined,
            libelle: raw.libelle,
            montant: raw.montant,
            status: raw.status,
            url: raw.url,
        }));
    },

    async getPdfUrl(achatId: string, pdfUrl: string): Promise<string | null> {
        console.log('🔍 [AchatService] Getting PDF for achat:', achatId);
        
        if (!pdfUrl) {
            return null;
        }

        // If already a SAS URL, return it directly
        if (pdfUrl.startsWith('http')) {
            return pdfUrl;
        }

        // Generate SAS URL for the PDF
        try {
            const response = await fetch(
                `${API_BASE_URL}/Achats/download_pdf/`,
                {
                    method: 'POST',
                    credentials: 'include',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({ file_url: pdfUrl }),
                }
            );

            if (!response.ok) {
                console.error('❌ [AchatService] PDF download failed:', response.status);
                return null;
            }

            const data = await response.json();
            console.log('📦 [AchatService] PDF response:', { success: data.success, hasUrl: !!data.url });
            return data.success && data.url ? data.url : null;
        } catch (error) {
            console.error('❌ [AchatService] Error:', error);
            return null;
        }
    },
};
