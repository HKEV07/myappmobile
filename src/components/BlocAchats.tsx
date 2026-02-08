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

interface AchatsKPIs {
    total_achats: number;
    nb_fournisseurs: number;
    factures_attente: number;
    moyenne_mensuelle: number;
}

interface DepenseCategorie {
    categorie: string;
    montant: number;
}

const BlocAchats: React.FC = () => {
    const { state } = useAuth();
    const [loading, setLoading] = useState(true);
    const [kpis, setKpis] = useState<AchatsKPIs | null>(null);
    const [depensesParCategorie, setDepensesParCategorie] = useState<DepenseCategorie[]>([]);
    const [error, setError] = useState<string | null>(null);

    useEffect(() => {
        fetchAchatsData();
    }, [state.userData?.entreprise_id]);

    const fetchAchatsData = async () => {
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
                console.log('🍪 Achats: Sending cookies:', headers['Cookie']);
            }

            const response = await fetch(
                `${API_BASE_URL}/api/dashboard/achats/?entreprise_id=${entreprise_id}`,
                {
                    method: 'GET',
                    credentials: 'include',
                    headers,
                }
            );

            if (!response.ok) {
                const errorText = await response.text();
                console.error('Response error:', errorText);
                throw new Error(`Erreur ${response.status}: Achats`);
            }

            const data: any = await response.json();
            console.log('Achats data:', data);

            if (data.success && data.data) {
                setKpis(data.data.kpis);
                const cleaned = (data.data.depenses_par_categorie || []).map((item: DepenseCategorie) => ({
                    ...item,
                    categorie: item.categorie.replace(/"/g, '').trim(),
                }));
                setDepensesParCategorie(cleaned);
            } else if (data.data) {
                setKpis(data.data.kpis);
                const cleaned = (data.data.depenses_par_categorie || []).map((item: DepenseCategorie) => ({
                    ...item,
                    categorie: item.categorie.replace(/"/g, '').trim(),
                }));
                setDepensesParCategorie(cleaned);
            }
        } catch (err) {
            console.error('Erreur achats:', err);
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

    const getTotalDepenses = () => {
        return depensesParCategorie.reduce((sum, item) => sum + Math.abs(item.montant), 0);
    };

    const getTopCategorie = () => {
        if (depensesParCategorie.length === 0) return null;
        return depensesParCategorie.reduce(
            (max, p) => (Math.abs(p.montant) > Math.abs(max.montant) ? p : max),
            depensesParCategorie[0]
        );
    };

    const getCategoryColor = (index: number) => {
        const colors = ['#3b82f6', '#8b5cf6', '#ec4899', '#f59e0b', '#10b981', '#ef4444'];
        return colors[index % colors.length];
    };

    if (loading) {
        return (
            <View style={styles.loadingContainer}>
                <ActivityIndicator size="large" color="#3b82f6" />
                <Text style={styles.loadingText}>Chargement...</Text>
            </View>
        );
    }

    if (error) {
        return (
            <View style={styles.errorContainer}>
                <Text style={styles.errorIcon}>⚠️</Text>
                <Text style={styles.errorText}>{error}</Text>
                <TouchableOpacity style={styles.retryButton} onPress={fetchAchatsData}>
                    <Text style={styles.retryButtonText}>Réessayer</Text>
                </TouchableOpacity>
            </View>
        );
    }

    const topCategorie = getTopCategorie();

    return (
        <View style={styles.container}>
            {/* Header */}
            <View style={styles.header}>
                <View style={styles.headerContent}>
                    <View style={styles.iconContainer}>
                        <Text style={styles.icon}>🛒</Text>
                    </View>
                    <View>
                        <Text style={styles.title}>Bloc Achats</Text>
                        <Text style={styles.subtitle}>Dépenses & Fournisseurs</Text>
                    </View>
                </View>
                {kpis && (
                    <View style={styles.badge}>
                        <Text style={styles.badgeText}>↘</Text>
                        <Text style={styles.badgeValue}>{formatMAD(Math.abs(kpis.total_achats))}</Text>
                    </View>
                )}
            </View>

            {/* KPIs */}
            {kpis && (
                <View style={styles.kpisContainer}>
                    <View style={[styles.kpiCard, styles.kpiCardBlue]}>
                        <Text style={styles.kpiLabel}>Total Achats</Text>
                        <Text style={styles.kpiValue}>{formatMAD(Math.abs(kpis.total_achats))}</Text>
                        <View style={styles.kpiIconContainer}>
                            <Text style={styles.kpiIcon}>💸</Text>
                        </View>
                    </View>

                    <View style={[styles.kpiCard, styles.kpiCardPurple]}>
                        <Text style={styles.kpiLabel}>Fournisseurs</Text>
                        <Text style={styles.kpiValue}>{kpis.nb_fournisseurs}</Text>
                        <View style={styles.kpiIconContainer}>
                            <Text style={styles.kpiIcon}>🚚</Text>
                        </View>
                    </View>
                </View>
            )}

            {/* Secondary KPIs */}
            {kpis && (
                <View style={styles.secondaryKpis}>
                    <View style={[styles.secondaryKpiCard, styles.secondaryKpiWarning]}>
                        <Text style={styles.secondaryKpiLabel}>Factures en attente</Text>
                        <Text style={styles.secondaryKpiValue}>{kpis.factures_attente}</Text>
                    </View>
                    <View style={[styles.secondaryKpiCard, styles.secondaryKpiInfo]}>
                        <Text style={styles.secondaryKpiLabel}>Moyenne mensuelle</Text>
                        <Text style={styles.secondaryKpiValue}>{formatMAD(kpis.moyenne_mensuelle)}</Text>
                    </View>
                </View>
            )}

            {/* Top Category */}
            {topCategorie && (
                <View style={styles.topCategoryCard}>
                    <Text style={styles.topCategoryLabel}>Catégorie principale</Text>
                    <Text style={styles.topCategoryName}>{topCategorie.categorie}</Text>
                    <Text style={styles.topCategoryValue}>{formatMAD(Math.abs(topCategorie.montant))}</Text>
                    <View style={styles.topCategoryBadge}>
                        <Text style={styles.topCategoryBadgeText}>🔝</Text>
                    </View>
                </View>
            )}

            {/* Categories List */}
            {depensesParCategorie.length > 0 && (
                <View style={styles.categoriesSection}>
                    <Text style={styles.categoriesTitle}>Dépenses par catégorie</Text>
                    <ScrollView style={styles.categoriesList} showsVerticalScrollIndicator={false}>
                        {depensesParCategorie.map((item, index) => {
                            const percentage = getTotalDepenses() > 0 ? (Math.abs(item.montant) / getTotalDepenses()) * 100 : 0;
                            const color = getCategoryColor(index);
                            return (
                                <View key={index} style={styles.categoryItem}>
                                    <View style={styles.categoryHeader}>
                                        <View style={styles.categoryInfo}>
                                            <View style={[styles.categoryDot, { backgroundColor: color }]} />
                                            <Text style={styles.categoryName}>{item.categorie}</Text>
                                        </View>
                                        <Text style={styles.categoryPercentage}>{percentage.toFixed(1)}%</Text>
                                    </View>
                                    <Text style={styles.categoryValue}>{formatMAD(Math.abs(item.montant))}</Text>
                                    <View style={styles.progressBar}>
                                        <View style={[styles.progressFill, { width: `${Math.min(percentage, 100)}%`, backgroundColor: color }]} />
                                    </View>
                                </View>
                            );
                        })}
                    </ScrollView>
                </View>
            )}

            {depensesParCategorie.length === 0 && !loading && (
                <View style={styles.emptyState}>
                    <Text style={styles.emptyIcon}>📦</Text>
                    <Text style={styles.emptyText}>Aucun achat disponible</Text>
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
        backgroundColor: '#fee2e2',
        paddingHorizontal: 14,
        paddingVertical: 8,
        borderRadius: 24,
        alignSelf: 'flex-start',
        shadowColor: '#ef4444',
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
        color: '#ef4444',
        letterSpacing: 0.2,
    },
    kpisContainer: {
        flexDirection: 'row',
        marginBottom: 16,
        gap: 14,
    },
    kpiCard: {
        flex: 1,
        padding: 18,
        borderRadius: 16,
        position: 'relative',
        borderWidth: 2,
        shadowColor: '#000',
        shadowOffset: { width: 0, height: 3 },
        shadowOpacity: 0.08,
        shadowRadius: 6,
        elevation: 3,
    },
    kpiCardBlue: {
        backgroundColor: '#dbeafe',
        borderColor: '#93c5fd',
    },
    kpiCardPurple: {
        backgroundColor: '#ede9fe',
        borderColor: '#c4b5fd',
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
        color: '#0f172a',
        letterSpacing: -0.5,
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
    secondaryKpis: {
        flexDirection: 'row',
        marginBottom: 20,
        gap: 14,
    },
    secondaryKpiCard: {
        flex: 1,
        padding: 16,
        borderRadius: 12,
        borderWidth: 2,
        shadowColor: '#000',
        shadowOffset: { width: 0, height: 2 },
        shadowOpacity: 0.05,
        shadowRadius: 4,
        elevation: 2,
    },
    secondaryKpiWarning: {
        backgroundColor: '#fef3c7',
        borderColor: '#fcd34d',
    },
    secondaryKpiInfo: {
        backgroundColor: '#e0f2fe',
        borderColor: '#7dd3fc',
    },
    secondaryKpiLabel: {
        fontSize: 11,
        color: '#78716c',
        marginBottom: 6,
        fontWeight: '700',
        textTransform: 'uppercase',
        letterSpacing: 0.5,
    },
    secondaryKpiValue: {
        fontSize: 18,
        fontWeight: '800',
        color: '#0f172a',
        letterSpacing: -0.3,
    },
    topCategoryCard: {
        backgroundColor: '#f3e8ff',
        padding: 20,
        borderRadius: 16,
        marginBottom: 20,
        position: 'relative',
        borderWidth: 2,
        borderColor: '#c084fc',
        shadowColor: '#8b5cf6',
        shadowOffset: { width: 0, height: 4 },
        shadowOpacity: 0.2,
        shadowRadius: 8,
        elevation: 4,
    },
    topCategoryLabel: {
        fontSize: 13,
        color: '#78716c',
        marginBottom: 6,
        fontWeight: '700',
        textTransform: 'uppercase',
        letterSpacing: 0.6,
    },
    topCategoryName: {
        fontSize: 20,
        fontWeight: '800',
        color: '#0f172a',
        marginBottom: 6,
        letterSpacing: 0.2,
    },
    topCategoryValue: {
        fontSize: 24,
        fontWeight: '900',
        color: '#7c3aed',
        letterSpacing: -0.5,
    },
    topCategoryBadge: {
        position: 'absolute',
        top: 14,
        right: 14,
        backgroundColor: '#a78bfa',
        paddingHorizontal: 10,
        paddingVertical: 6,
        borderRadius: 14,
        shadowColor: '#7c3aed',
        shadowOffset: { width: 0, height: 2 },
        shadowOpacity: 0.3,
        shadowRadius: 4,
        elevation: 2,
    },
    topCategoryBadgeText: {
        fontSize: 12,
        fontWeight: '700',
        color: '#ffffff',
        letterSpacing: 0.3,
    },
    categoriesSection: {
        marginTop: 12,
    },
    categoriesTitle: {
        fontSize: 16,
        fontWeight: '800',
        color: '#0f172a',
        marginBottom: 16,
        letterSpacing: 0.3,
    },
    categoriesList: {
        maxHeight: 300,
    },
    categoryItem: {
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
    categoryHeader: {
        flexDirection: 'row',
        justifyContent: 'space-between',
        alignItems: 'center',
        marginBottom: 6,
    },
    categoryInfo: {
        flexDirection: 'row',
        alignItems: 'center',
        flex: 1,
    },
    categoryDot: {
        width: 10,
        height: 10,
        borderRadius: 5,
        marginRight: 10,
        shadowColor: '#000',
        shadowOffset: { width: 0, height: 1 },
        shadowOpacity: 0.2,
        shadowRadius: 2,
        elevation: 1,
    },
    categoryName: {
        fontSize: 15,
        fontWeight: '700',
        color: '#0f172a',
        flex: 1,
        letterSpacing: 0.2,
    },
    categoryPercentage: {
        fontSize: 13,
        fontWeight: '700',
        color: '#3b82f6',
        marginLeft: 10,
        letterSpacing: 0.2,
    },
    categoryValue: {
        fontSize: 18,
        fontWeight: '800',
        color: '#3b82f6',
        marginBottom: 10,
        marginLeft: 20,
        letterSpacing: 0.2,
    },
    progressBar: {
        height: 8,
        backgroundColor: '#e2e8f0',
        borderRadius: 4,
        overflow: 'hidden',
        marginLeft: 20,
        shadowColor: '#000',
        shadowOffset: { width: 0, height: 1 },
        shadowOpacity: 0.05,
        shadowRadius: 2,
    },
    progressFill: {
        height: '100%',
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

export default BlocAchats;
