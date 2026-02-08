import { API_BASE_URL } from '../config';
import AsyncStorage from '@react-native-async-storage/async-storage';

export interface FactureItem {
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
    devis_numero?: string;
    bc_numero?: string;
}

export interface FactureListResponse {
    success: boolean;
    data: FactureItem[];
    error?: string;
}

export const FactureService = {
    async getFactures(entrepriseId: string): Promise<FactureItem[]> {
        console.log('🔍 [FactureService] Fetching factures for entreprise:', entrepriseId);
        
        const csrfToken = await AsyncStorage.getItem('csrftoken');
        const headers: HeadersInit = {
            'Content-Type': 'application/json',
        };
        if (csrfToken) {
            headers['X-CSRFToken'] = csrfToken;
        }
        
        const response = await fetch(
            `${API_BASE_URL}/Facturations/Factures/get_factures/?entreprise_id=${entrepriseId}`,
            {
                method: 'GET',
                credentials: 'include',
                headers,
            }
        );

        if (!response.ok) {
            let errorMessage = 'Erreur lors du chargement des factures';
            try {
                const errorData = await response.json();
                errorMessage = errorData?.error || errorMessage;
            } catch {
                // ignore
            }
            console.error('❌ [FactureService] Error:', errorMessage);
            throw new Error(errorMessage);
        }

        const data = (await response.json()) as FactureListResponse;
        console.log('📦 [FactureService] Response:', { success: data.success, count: data.data?.length });
        if (!data.success || !Array.isArray(data.data)) {
            throw new Error(data.error || 'Réponse invalide du serveur');
        }

        return data.data;
    },

    async getPdfUrl(factureId: string, entrepriseId: string): Promise<string | null> {
        // Use the pdf_urls endpoint which generates SAS tokens
        console.log('🔍 [FactureService] Getting PDF for facture:', factureId, 'entreprise:', entrepriseId);
        const endpoint = `${API_BASE_URL}/Facturations/Factures/pdf_urls/?entreprise_id=${entrepriseId}`;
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
                console.error('❌ [FactureService] PDF endpoint failed:', response.status);
                return null;
            }

            const data = await response.json();
            console.log('📦 [FactureService] PDF response:', { success: data.success, count: data.factures?.length });
            if (data.success && Array.isArray(data.factures)) {
                // Find the specific facture by ID
                const facture = data.factures.find((f: any) => f.id === factureId || f.id === String(factureId));
                console.log('🔎 [FactureService] Found facture:', facture ? 'YES' : 'NO', facture?.pdf_url ? 'with PDF' : 'no PDF');
                return facture?.pdf_url || null;
            }

            console.warn('⚠️ [FactureService] Invalid PDF response structure');
            return null;
        } catch (error) {
            console.error('❌ [FactureService] Error:', error);
            return null;
        }
    },
};
