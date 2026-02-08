import React, { useState, useEffect } from 'react';
import {
    View,
    Text,
    StyleSheet,
    ActivityIndicator,
    TouchableOpacity,
    ScrollView,
} from 'react-native';
import { API_BASE_URL } from '../config';
import { useAuth } from '../contexts/AuthContext';
import AsyncStorage from '@react-native-async-storage/async-storage';

interface VentesKPIs {
    total_ventes: number;
    devis_attente: number;
}

interface CAProduit {
    produit: string;
    montant: number;
}

const BlocVentes: React.FC = () => {
    const { state } = useAuth();
    const [loading, setLoading] = useState(true);
    const [kpis, setKpis] = useState<VentesKPIs | null>(null);
    const [caParProduit, setCaParProduit] = useState<CAProduit[]>([]);
    const [error, setError] = useState<string | null>(null);

    useEffect(() => {
        fetchVentesData();
    }, [state.userData?.entreprise_id]);

    const fetchVentesData = async () => {
        setLoading(true);
        setError(null);
        try {
            // Get entreprise_id from auth context
            const entreprise_id = state.userData?.entreprise_id || state.userData?.cabinet_id;
            if (!entreprise_id) {
                setError('Entreprise ID non disponible');
                setLoading(false);
                return;
            }

            // Get session ID and CSRF token
            const sessionId = await AsyncStorage.getItem('sessionid');
            const csrfToken = await AsyncStorage.getItem('csrftoken');

            const headers: any = {
                'Content-Type': 'application/json',
            };

            // Build cookie header with both sessionid and csrftoken
            const cookieParts = [];
            if (sessionId) cookieParts.push(`sessionid=${sessionId}`);
            if (csrfToken) cookieParts.push(`csrftoken=${csrfToken}`);

            if (cookieParts.length > 0) {
                headers['Cookie'] = cookieParts.join('; ');
                console.log('🍪 Ventes: Sending cookies:', headers['Cookie']);
            }

            const response = await fetch(
                `${API_BASE_URL}/api/dashboard/ventes/?entreprise_id=${entreprise_id}`,
                {
                    method: 'GET',
                    credentials: 'include',
                    headers,
                }
            );

            if (!response.ok) {
                const errorText = await response.text();
                console.error('Response error:', errorText);
                throw new Error(`Erreur ${response.status}: Ventes`);
            }

            const data: any = await response.json();
            console.log('Ventes data:', data);

            if (data.success && data.data) {
                setKpis(data.data.kpis);
                setCaParProduit(data.data.ca_par_produit || []);
            } else if (data.data) {
                setKpis(data.data.kpis);
                setCaParProduit(data.data.ca_par_produit || []);
            }
        } catch (err) {
            console.error('Erreur ventes:', err);
            setError(err instanceof Error ? err.message : 'Erreur inconnue');
        } finally {
            setLoading(false);
        }
    };

    const formatMAD = (value: number) => {
        if (Math.abs(value) >= 1000000) {
            return `${(value / 1000000).toFixed(1)}M DH`;
        } else if (Math.abs(value) >= 1000) {
            return `${(value / 1000).toFixed(1)}K DH`;
        }
        return `${value.toFixed(0)} DH`;
    };

    const getTotalCA = () => {
        return caParProduit.reduce((sum, item) => sum + item.montant, 0);
    };

    const getTopProduct = () => {
        if (caParProduit.length === 0) return null;
        return caParProduit.reduce((max, p) => (p.montant > max.montant ? p : max), caParProduit[0]);
    };

    if (loading) {
        return (
            <View style={styles.loadingContainer}>
                <ActivityIndicator size="large" color="#10b981" />
                <Text style={styles.loadingText}>Chargement...</Text>
            </View>
        );
    }

    if (error) {
        return (
            <View style={styles.errorContainer}>
                <Text style={styles.errorIcon}>⚠️</Text>
                <Text style={styles.errorText}>{error}</Text>
                <TouchableOpacity style={styles.retryButton} onPress={fetchVentesData}>
                    <Text style={styles.retryButtonText}>Réessayer</Text>
                </TouchableOpacity>
            </View>
        );
    }

    const topProduct = getTopProduct();

    return (
        <View style={styles.container}>
            {/* Header */}
            <View style={styles.header}>
                <View style={styles.headerContent}>
                    <View style={styles.iconContainer}>
                        <Text style={styles.icon}>📈</Text>
                    </View>
                    <View>
                        <Text style={styles.title}>Bloc Ventes</Text>
                        <Text style={styles.subtitle}>Performance commerciale</Text>
                    </View>
                </View>
                {kpis && (
                    <View style={styles.badge}>
                        <Text style={styles.badgeText}>↗</Text>
                        <Text style={styles.badgeValue}>{formatMAD(kpis.total_ventes)}</Text>
                    </View>
                )}
            </View>

            {/* KPIs */}
            {kpis && (
                <View style={styles.kpisContainer}>
                    <View style={styles.kpiCard}>
                        <Text style={styles.kpiLabel}>Total Ventes</Text>
                        <Text style={styles.kpiValue}>{formatMAD(kpis.total_ventes)}</Text>
                        <View style={styles.kpiIconContainer}>
                            <Text style={styles.kpiIcon}>💰</Text>
                        </View>
                    </View>

                    <View style={styles.kpiCard}>
                        <Text style={styles.kpiLabel}>Devis en attente</Text>
                        <Text style={[styles.kpiValue, styles.warningText]}>{kpis.devis_attente}</Text>
                        <View style={styles.kpiIconContainer}>
                            <Text style={styles.kpiIcon}>⏳</Text>
                        </View>
                    </View>
                </View>
            )}

            {/* Top Product */}
            {topProduct && (
                <View style={styles.topProductCard}>
                    <Text style={styles.topProductLabel}>Meilleur Produit</Text>
                    <Text style={styles.topProductName}>{topProduct.produit}</Text>
                    <Text style={styles.topProductValue}>{formatMAD(topProduct.montant)}</Text>
                    <View style={styles.topProductBadge}>
                        <Text style={styles.topProductBadgeText}>🏆 TOP</Text>
                    </View>
                </View>
            )}

            {/* Products List */}
            {caParProduit.length > 0 && (
                <View style={styles.productsSection}>
                    <Text style={styles.productsTitle}>CA par produit</Text>
                    <ScrollView style={styles.productsList} showsVerticalScrollIndicator={false}>
                        {caParProduit.map((item, index) => {
                            const percentage = getTotalCA() > 0 ? (item.montant / getTotalCA()) * 100 : 0;
                            return (
                                <View key={index} style={styles.productItem}>
                                    <View style={styles.productInfo}>
                                        <Text style={styles.productName}>{item.produit}</Text>
                                        <Text style={styles.productPercentage}>{percentage.toFixed(1)}%</Text>
                                    </View>
                                    <Text style={styles.productValue}>{formatMAD(item.montant)}</Text>
                                    <View style={styles.progressBar}>
                                        <View style={[styles.progressFill, { width: `${Math.min(percentage, 100)}%` }]} />
                                    </View>
                                </View>
                            );
                        })}
                    </ScrollView>
                </View>
            )}

            {caParProduit.length === 0 && !loading && (
                <View style={styles.emptyState}>
                    <Text style={styles.emptyIcon}>📦</Text>
                    <Text style={styles.emptyText}>Aucune vente disponible</Text>
                </View>
            )}
        </View>
    );
};

const styles = StyleSheet.create({
    container: {
        backgroundColor: '#ffffff',
        borderRadius: 20,
        padding: 20,
        marginBottom: 16,
        shadowColor: '#000',
        shadowOffset: { width: 0, height: 4 },
        shadowOpacity: 0.12,
        shadowRadius: 10,
        elevation: 5,
    },
    loadingContainer: {
        padding: 50,
        alignItems: 'center',
        justifyContent: 'center',
    },
    loadingText: {
        marginTop: 14,
        fontSize: 15,
        color: '#64748b',
        fontWeight: '500',
    },
    errorContainer: {
        padding: 50,
        alignItems: 'center',
        justifyContent: 'center',
        backgroundColor: '#fef2f2',
        borderRadius: 16,
    },
    errorIcon: {
        fontSize: 56,
        marginBottom: 14,
    },
    errorText: {
        fontSize: 15,
        color: '#ef4444',
        textAlign: 'center',
        marginBottom: 20,
        fontWeight: '500',
    },
    retryButton: {
        backgroundColor: '#3b82f6',
        paddingHorizontal: 28,
        paddingVertical: 14,
        borderRadius: 12,
        shadowColor: '#3b82f6',
        shadowOffset: { width: 0, height: 2 },
        shadowOpacity: 0.3,
        shadowRadius: 4,
        elevation: 3,
    },
    retryButtonText: {
        color: '#ffffff',
        fontWeight: '700',
        fontSize: 15,
        letterSpacing: 0.3,
    },
    header: {
        marginBottom: 20,
        paddingBottom: 18,
        borderBottomWidth: 2,
        borderBottomColor: '#f1f5f9',
    },
    headerContent: {
        flexDirection: 'row',
        alignItems: 'center',
        marginBottom: 10,
    },
    iconContainer: {
        width: 56,
        height: 56,
        backgroundColor: '#dbeafe',
        borderRadius: 16,
        justifyContent: 'center',
        alignItems: 'center',
        marginRight: 14,
        shadowColor: '#3b82f6',
        shadowOffset: { width: 0, height: 2 },
        shadowOpacity: 0.2,
        shadowRadius: 6,
        elevation: 3,
    },
    icon: {
        fontSize: 28,
    },
    title: {
        fontSize: 20,
        fontWeight: '800',
        color: '#0f172a',
        marginBottom: 4,
        letterSpacing: 0.3,
    },
    subtitle: {
        fontSize: 13,
        color: '#64748b',
        fontWeight: '500',
    },
    badge: {
        flexDirection: 'row',
        alignItems: 'center',
        backgroundColor: '#d1fae5',
        paddingHorizontal: 14,
        paddingVertical: 8,
        borderRadius: 24,
        alignSelf: 'flex-start',
        shadowColor: '#10b981',
        shadowOffset: { width: 0, height: 2 },
        shadowOpacity: 0.2,
        shadowRadius: 4,
        elevation: 2,
    },
    badgeText: {
        fontSize: 16,
        marginRight: 6,
    },
    badgeValue: {
        fontSize: 15,
        fontWeight: '800',
        color: '#10b981',
        letterSpacing: 0.2,
    },
    kpisContainer: {
        flexDirection: 'row',
        marginBottom: 20,
        gap: 14,
    },
    kpiCard: {
        flex: 1,
        backgroundColor: '#f0fdf4',
        padding: 18,
        borderRadius: 16,
        position: 'relative',
        borderWidth: 2,
        borderColor: '#d1fae5',
        shadowColor: '#10b981',
        shadowOffset: { width: 0, height: 3 },
        shadowOpacity: 0.15,
        shadowRadius: 6,
        elevation: 3,
    },
    kpiLabel: {
        fontSize: 12,
        color: '#64748b',
        marginBottom: 10,
        fontWeight: '600',
        textTransform: 'uppercase',
        letterSpacing: 0.5,
    },
    kpiValue: {
        fontSize: 22,
        fontWeight: '800',
        color: '#10b981',
        letterSpacing: -0.5,
    },
    warningText: {
        color: '#f59e0b',
    },
    kpiIconContainer: {
        position: 'absolute',
        top: 14,
        right: 14,
    },
    kpiIcon: {
        fontSize: 24,
        opacity: 0.7,
    },
    topProductCard: {
        backgroundColor: '#fef3c7',
        padding: 20,
        borderRadius: 16,
        marginBottom: 20,
        position: 'relative',
        borderWidth: 2,
        borderColor: '#fbbf24',
        shadowColor: '#d97706',
        shadowOffset: { width: 0, height: 4 },
        shadowOpacity: 0.2,
        shadowRadius: 8,
        elevation: 4,
    },
    topProductLabel: {
        fontSize: 13,
        color: '#78716c',
        marginBottom: 6,
        fontWeight: '700',
        textTransform: 'uppercase',
        letterSpacing: 0.6,
    },
    topProductName: {
        fontSize: 20,
        fontWeight: '800',
        color: '#0f172a',
        marginBottom: 6,
        letterSpacing: 0.2,
    },
    topProductValue: {
        fontSize: 24,
        fontWeight: '900',
        color: '#d97706',
        letterSpacing: -0.5,
    },
    topProductBadge: {
        position: 'absolute',
        top: 14,
        right: 14,
        backgroundColor: '#fbbf24',
        paddingHorizontal: 10,
        paddingVertical: 6,
        borderRadius: 14,
        shadowColor: '#d97706',
        shadowOffset: { width: 0, height: 2 },
        shadowOpacity: 0.3,
        shadowRadius: 4,
        elevation: 2,
    },
    topProductBadgeText: {
        fontSize: 11,
        fontWeight: '800',
        color: '#ffffff',
        letterSpacing: 0.5,
    },
    productsSection: {
        marginTop: 12,
    },
    productsTitle: {
        fontSize: 16,
        fontWeight: '800',
        color: '#0f172a',
        marginBottom: 16,
        letterSpacing: 0.3,
    },
    productsList: {
        maxHeight: 300,
    },
    productItem: {
        paddingVertical: 16,
        paddingHorizontal: 16,
        backgroundColor: '#ffffff',
        borderRadius: 12,
        marginBottom: 10,
        borderWidth: 1,
        borderColor: '#f1f5f9',
        shadowColor: '#000',
        shadowOffset: { width: 0, height: 2 },
        shadowOpacity: 0.05,
        shadowRadius: 4,
        elevation: 1,
    },
    productInfo: {
        flexDirection: 'row',
        justifyContent: 'space-between',
        marginBottom: 6,
    },
    productName: {
        fontSize: 15,
        fontWeight: '700',
        color: '#0f172a',
        flex: 1,
        letterSpacing: 0.2,
    },
    productPercentage: {
        fontSize: 13,
        fontWeight: '700',
        color: '#10b981',
        marginLeft: 10,
        letterSpacing: 0.2,
    },
    productValue: {
        fontSize: 18,
        fontWeight: '800',
        color: '#10b981',
        marginBottom: 10,
        letterSpacing: 0.2,
    },
    progressBar: {
        height: 8,
        backgroundColor: '#e2e8f0',
        borderRadius: 4,
        overflow: 'hidden',
        shadowColor: '#000',
        shadowOffset: { width: 0, height: 1 },
        shadowOpacity: 0.05,
        shadowRadius: 2,
    },
    progressFill: {
        height: '100%',
        backgroundColor: '#10b981',
        borderRadius: 4,
    },
    emptyState: {
        padding: 60,
        alignItems: 'center',
        backgroundColor: '#f8fafc',
        borderRadius: 16,
        marginTop: 20,
    },
    emptyIcon: {
        fontSize: 56,
        marginBottom: 16,
        opacity: 0.3,
    },
    emptyText: {
        fontSize: 15,
        color: '#94a3b8',
        fontWeight: '500',
        textAlign: 'center',
    },
});

export default BlocVentes;
