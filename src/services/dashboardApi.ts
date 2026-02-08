/**
 * API Helper for Dashboard Components
 * 
 * This file provides helper functions to fetch data from the backend
 * with proper authentication and error handling.
 */

import { API_BASE_URL } from '../config';
import AsyncStorage from '@react-native-async-storage/async-storage';

/**
 * Get entreprise_id from auth context or storage
 */
export const getEntrepriseId = async (): Promise<number | null> => {
  try {
    // From AsyncStorage (for React Native)
    const entrepriseId = await AsyncStorage.getItem('entreprise_id');
    return entrepriseId ? parseInt(entrepriseId, 10) : null;
  } catch (error) {
    console.warn('Error getting entreprise_id:', error);
    return null;
  }
};

/**
 * Get session ID from storage
 */
export const getSessionId = async (): Promise<string | null> => {
  try {
    return await AsyncStorage.getItem('sessionid');
  } catch (error) {
    console.warn('Error getting sessionid:', error);
    return null;
  }
};

/**
 * Fetch data from API with error handling using session authentication
 */
export const fetchFromAPI = async <T>(
  endpoint: string,
  params?: Record<string, any>
): Promise<{ success: boolean; data?: T; error?: string }> => {
  try {
    // Build query string
    const queryParams = new URLSearchParams();
    if (params) {
      Object.entries(params).forEach(([key, value]) => {
        if (value !== null && value !== undefined) {
          queryParams.append(key, String(value));
        }
      });
    }

    const url = `${API_BASE_URL}${endpoint}${
      queryParams.toString() ? `?${queryParams.toString()}` : ''
    }`;

    // Get session ID and build headers
    const sessionId = await getSessionId();
    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
    };

    // Add session cookie to headers if available
    if (sessionId) {
      headers['Cookie'] = `sessionid=${sessionId}`;
      console.log(`🍪 Sending Cookie to ${endpoint}:`, headers['Cookie']);
    } else {
      console.warn(`⚠️ No sessionId available for ${endpoint}`);
    }

    console.log(`📡 Fetching ${endpoint} with headers:`, headers);

    const response = await fetch(url, {
      method: 'GET',
      credentials: 'include',
      headers,
    });

    console.log(`📊 Response status for ${endpoint}:`, response.status);

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      const errorMessage = errorData?.detail || errorData?.error || `HTTP ${response.status}`;
      console.error(`❌ API Error [${endpoint}]:`, errorMessage);
      throw new Error(errorMessage);
    }

    const data = await response.json();
    return { success: true, data };
  } catch (error) {
    console.error(`API Error [${endpoint}]:`, error);
    return {
      success: false,
      error: error instanceof Error ? error.message : 'Unknown error',
    };
  }
};

/**
 * Fetch Ventes Dashboard Data
 */
export const fetchVentesDashboard = async () => {
  const entrepriseId = await getEntrepriseId();
  return fetchFromAPI('/api/dashboard/ventes/', {
    entreprise_id: entrepriseId,
  });
};

/**
 * Fetch Achats Dashboard Data
 */
export const fetchAchatsDashboard = async () => {
  const entrepriseId = await getEntrepriseId();
  return fetchFromAPI('/api/dashboard/achats/', {
    entreprise_id: entrepriseId,
  });
};

/**
 * Fetch Flux Tresorerie Data
 */
export const fetchFluxTresorerie = async (
  period: '7days' | '30days' | 'historic' = '30days'
) => {
  const entrepriseId = await getEntrepriseId();
  return fetchFromAPI('/api/dashboard/flux-tresorerie/', {
    period,
    entreprise_id: entrepriseId,
  });
};

/**
 * Fetch Solde Initial
 */
export const fetchSoldeInitial = async () => {
  const entrepriseId = await getEntrepriseId();
  return fetchFromAPI('/api/dashboard/solde-initial/', {
    entreprise_id: entrepriseId,
  });
};

/**
 * Format currency in MAD
 */
export const formatMAD = (value: number): string => {
  if (Math.abs(value) >= 1000000) {
    return `${(value / 1000000).toFixed(1)}M DH`;
  } else if (Math.abs(value) >= 1000) {
    return `${(value / 1000).toFixed(1)}K DH`;
  }
  return `${value.toFixed(0)} DH`;
};

/**
 * Format percentage
 */
export const formatPercent = (value: number): string => {
  return `${value.toFixed(1)}%`;
};

/**
 * Get color based on value (for positive/negative indicators)
 */
export const getValueColor = (value: number): string => {
  return value >= 0 ? '#10b981' : '#ef4444'; // green / red
};

/**
 * Truncate long text
 */
export const truncateText = (text: string, maxLength: number = 30): string => {
  if (text.length <= maxLength) return text;
  return `${text.substring(0, maxLength)}...`;
};
