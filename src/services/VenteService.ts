import { API_BASE_URL } from '../config';
import AsyncStorage from '@react-native-async-storage/async-storage';

export interface VenteItem {
    id: string;
    numero: string;
    client: string;
    date: string;
    montant_ht?: number;
    montant_ttc: number;
    statut?: string;
    pdf_url?: string;
}

export interface VenteListResponse {
    status: string;
    factures: VenteItem[];
    url: string[];
    count: number;
    message?: string;
}

export const VenteService = {
    async getVentes(entrepriseId: string): Promise<VenteItem[]> {
        console.log('🔍 [VenteService] Fetching ventes for entreprise:', entrepriseId);
        
        // Get CSRF token from storage
        const csrfToken = await AsyncStorage.getItem('csrftoken');
        
        const headers: HeadersInit = {
            'Content-Type': 'application/json',
        };
        
        if (csrfToken) {
            headers['X-CSRFToken'] = csrfToken;
        }
        
        const response = await fetch(
            `${API_BASE_URL}/Ventes/get_ventes/?entreprise_id=${entrepriseId}`,
            {
                method: 'GET',
                credentials: 'include',
                headers,
            }
        );

        if (!response.ok) {
            let errorMessage = 'Erreur lors du chargement des ventes';
            try {
                const errorData = await response.json();
                errorMessage = errorData?.error || errorMessage;
            } catch {
                // ignore
            }
            console.error('❌ [VenteService] Error:', errorMessage);
            throw new Error(errorMessage);
        }

        const data = await response.json();
        console.log('📦 [VenteService] Response:', { status: data.status, count: data.factures?.length });
        
        // Backend returns {factures: [], status: 'success'}
        if (!data.factures || !Array.isArray(data.factures)) {
            throw new Error(data.message || 'Réponse invalide du serveur');
        }

        return data.factures;
    },

    async getPdfUrl(venteId: string, pdfUrl: string): Promise<string | null> {
        console.log('🔍 [VenteService] Getting PDF for vente:', venteId);
        
        if (!pdfUrl) {
            return null;
        }

        // Generate SAS URL for the PDF
        try {
            const response = await fetch(
                `${API_BASE_URL}/Ventes/generate_sas_url/`,
                {
                    method: 'POST',
                    credentials: 'include',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({ blob_path: pdfUrl }),
                }
            );

            if (!response.ok) {
                console.error('❌ [VenteService] PDF generation failed:', response.status);
                return null;
            }

            const data = await response.json();
            console.log('📦 [VenteService] PDF response:', { success: data.success, hasUrl: !!data.sas_url });
            return data.success && data.sas_url ? data.sas_url : null;
        } catch (error) {
            console.error('❌ [VenteService] Error:', error);
            return null;
        }
    },
};
