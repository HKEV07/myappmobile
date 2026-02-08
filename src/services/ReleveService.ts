import { API_BASE_URL } from '../config';
import AsyncStorage from '@react-native-async-storage/async-storage';

export interface ReleveItem {
    id: string;
    compte_id: string;
    compte_nom?: string;
    date_debut: string;
    date_fin: string;
    solde_initial: number;
    solde_final: number;
    nb_mouvements?: number;
    pdf_url?: string;
    // Raw/alternate fields from backend
    url?: string;
}

export interface ReleveListResponse {
    status: string;
    releves: ReleveItem[];
    urls: string[];
    count: number;
    message?: string;
}

export const ReleveService = {
    async getReleves(entrepriseId: string): Promise<ReleveItem[]> {
        console.log('🔍 [ReleveService] Fetching releves for entreprise:', entrepriseId);
        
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
            `${API_BASE_URL}/api/get_relives/?entreprise_id=${entrepriseId}`,
            {
                method: 'GET',
                credentials: 'include',
                headers,
            }
        );

        if (!response.ok) {
            let errorMessage = 'Erreur lors du chargement des relevés bancaires';
            let rawBody = '';
            try {
                const contentType = response.headers.get('content-type') || '';
                if (contentType.includes('application/json')) {
                    const errorData = await response.json();
                    errorMessage = errorData?.error || errorData?.message || errorMessage;
                    rawBody = JSON.stringify(errorData);
                } else {
                    rawBody = await response.text();
                }
            } catch {
                // ignore
            }
            console.error('❌ [ReleveService] Error:', {
                status: response.status,
                statusText: response.statusText,
                body: rawBody,
            });
            throw new Error(errorMessage);
        }

        const data = await response.json();
        console.log('📦 [ReleveService] Response:', { status: data.status, count: data.releves?.length });
        
        // Backend returns {releves: [], status: 'success'}
        if (!data.releves || !Array.isArray(data.releves)) {
            throw new Error(data.message || 'Réponse invalide du serveur');
        }

        // Normalize backend fields to match frontend expectations
        return data.releves.map((raw: any) => ({
            id: String(raw.id ?? ''),
            compte_id: String(raw.compte_id ?? raw.compte_bancaire_id ?? ''),
            compte_nom: raw.compte_nom ?? raw['Nom de la Banque'] ?? raw.compte_bancaire__nom_banque ?? '',
            date_debut: raw.date_debut ?? raw['Date début'] ?? raw.date_init ?? '',
            date_fin: raw.date_fin ?? raw['Date fin'] ?? raw.date_end ?? '',
            solde_initial: Number(raw.solde_initial ?? raw['Solde début'] ?? raw.solde_init ?? 0),
            solde_final: Number(raw.solde_final ?? raw['Solde fin'] ?? raw.solde_end ?? 0),
            nb_mouvements: raw.nb_mouvements ?? raw.nb_mvt ?? undefined,
            pdf_url: raw.pdf_url ?? raw.url ?? undefined,
            url: raw.url,
        }));
    },

    async getPdfUrl(releveId: string, pdfFilename: string): Promise<string | null> {
        console.log('🔍 [ReleveService] Getting PDF for releve:', releveId);
        
        if (!pdfFilename) {
            return null;
        }

        // If already a SAS URL, return it directly
        if (pdfFilename.startsWith('http')) {
            return pdfFilename;
        }

        // Generate SAS URL for the PDF
        try {
            const response = await fetch(
                `${API_BASE_URL}/api/generate_sas_url/`,
                {
                    method: 'POST',
                    credentials: 'include',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({ pdf_filename: pdfFilename }),
                }
            );

            if (!response.ok) {
                console.error('❌ [ReleveService] PDF generation failed:', response.status);
                return null;
            }

            const data = await response.json();
            console.log('📦 [ReleveService] PDF response:', { success: data.success, hasUrl: !!data.sas_url });
            return data.success && data.sas_url ? data.sas_url : null;
        } catch (error) {
            console.error('❌ [ReleveService] Error:', error);
            return null;
        }
    },
};
