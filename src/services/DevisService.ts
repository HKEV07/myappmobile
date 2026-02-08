import { API_BASE_URL } from '../config';
import AsyncStorage from '@react-native-async-storage/async-storage';

export interface DevisItem {
    id: string;
    numero: string;
    client: string;
    client_telephone?: string;
    date: string;
    montantHT?: number;
    montantTTC: number;
    statut: string;
    type?: string;
    intitule?: string;
    reglement?: string;
    remise?: number;
    sous_total_ht?: number;
    remise_global?: number;
    encaisse?: number;
}

export interface DevisListResponse {
    success: boolean;
    devis: DevisItem[];
    count: number;
    entreprise_id: number;
    error?: string;
}

export const DevisService = {
    async getDevis(entrepriseId: string): Promise<DevisItem[]> {
        console.log('🔍 [DevisService] Fetching devis for entreprise:', entrepriseId);
        
        const csrfToken = await AsyncStorage.getItem('csrftoken');
        const headers: HeadersInit = {
            'Content-Type': 'application/json',
        };
        if (csrfToken) {
            headers['X-CSRFToken'] = csrfToken;
        }
        
        const response = await fetch(
            `${API_BASE_URL}/Facturations/Devis/get_devis/?entreprise_id=${entrepriseId}`,
            {
                method: 'GET',
                credentials: 'include',
                headers,
            }
        );

        if (!response.ok) {
            let errorMessage = 'Erreur lors du chargement des devis';
            try {
                const errorData = await response.json();
                errorMessage = errorData?.error || errorMessage;
            } catch {
                // ignore
            }
            console.error('❌ [DevisService] Error:', errorMessage);
            throw new Error(errorMessage);
        }

        const data = (await response.json()) as DevisListResponse;
        console.log('📦 [DevisService] Response:', { success: data.success, count: data.devis?.length });
        if (!data.success || !Array.isArray(data.devis)) {
            throw new Error(data.error || 'Réponse invalide du serveur');
        }

        return data.devis;
    },

    async getPdfUrl(devisId: string, entrepriseId: string): Promise<string | null> {
        console.log('🔍 [DevisService] Getting PDF for devis:', devisId, 'entreprise:', entrepriseId);
        const endpoint = `${API_BASE_URL}/Facturations/Devis/${devisId}/get_pdf/?entreprise_id=${entrepriseId}`;
        try {
            const csrfToken = await AsyncStorage.getItem('csrftoken');
            const headers: HeadersInit = {
                'Content-Type': 'application/json',
            };
            if (csrfToken) {
                headers['X-CSRFToken'] = csrfToken;
            }
            
            const response = await fetch(endpoint, {
                method: 'GET',
                credentials: 'include',
                headers,
            });

            if (!response.ok) {
                console.error('❌ [DevisService] PDF endpoint failed:', response.status);
                return null;
            }

            const data = await response.json();
            console.log('📦 [DevisService] PDF response:', { success: data.success, hasPdfUrl: !!data.pdf_url, source: data.source });
            
            if (data.success && data.pdf_url) {
                return data.pdf_url;
            }

            console.warn('⚠️ [DevisService] No PDF URL in response');
            return null;
        } catch (error) {
            console.error('❌ [DevisService] Error:', error);
            return null;
        }
    },
};
