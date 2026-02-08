import React, { useState, useEffect } from 'react';
import {
    View,
    Text,
    StyleSheet,
    ActivityIndicator,
    TouchableOpacity,
    Dimensions,
} from 'react-native';
import { API_BASE_URL } from '../config';
import { useAuth } from '../contexts/AuthContext';
import AsyncStorage from '@react-native-async-storage/async-storage';

const { width } = Dimensions.get('window');

interface FluxData {
    mois: string;
    credits: number;
    debits: number;
    solde: number;
}

const FluxTresorerie: React.FC = () => {
    const { state } = useAuth();
    const [loading, setLoading] = useState(true);
    const [fluxData, setFluxData] = useState<FluxData[]>([]);
    const [period, setPeriod] = useState<'7days' | '30days' | 'historic'>('30days');
    const [error, setError] = useState<string | null>(null);

    useEffect(() => {
        fetchFluxData();
    }, [period, state.userData?.entreprise_id]);

    const fetchFluxData = async () => {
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
                console.log('🍪 Flux: Sending cookies:', headers['Cookie']);
            }

            const response = await fetch(
                `${API_BASE_URL}/api/dashboard/flux-tresorerie/?period=${period}&entreprise_id=${entreprise_id}`,
                {
                    method: 'GET',
                    credentials: 'include',
                    headers,
                }
            );

            if (!response.ok) {
                const errorText = await response.text();
                console.error('Response error:', errorText);
                throw new Error(`Erreur ${response.status}: Flux de trésorerie`);
            }

            const data: any = await response.json();
            console.log('Flux data:', data);

            if (data.success && data.data) {
                setFluxData(data.data);
            } else if (data.data) {
                setFluxData(data.data);
            } else {
                setFluxData([]);
            }
        } catch (err) {
            console.error('Erreur flux:', err);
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

    const getTotalCredits = () => {
        return fluxData.reduce((sum, item) => sum + item.credits, 0);
    };

    const getTotalDebits = () => {
        return fluxData.reduce((sum, item) => sum + Math.abs(item.debits), 0);
    };

    const getSoldeFinal = () => {
        if (fluxData.length === 0) return 0;
        return fluxData[fluxData.length - 1].solde;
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
                <TouchableOpacity style={styles.retryButton} onPress={fetchFluxData}>
                    <Text style={styles.retryButtonText}>Réessayer</Text>
                </TouchableOpacity>
            </View>
        );
    }

    return (
        <View style={styles.container}>
            {/* Header */}
            <View style={styles.header}>
                <View style={styles.headerContent}>
                    <View style={styles.iconContainer}>
                        <Text style={styles.icon}>💳</Text>
                    </View>
                    <View>
                        <Text style={styles.title}>Flux de Trésorerie</Text>
                        <Text style={styles.subtitle}>Gestion bancaire</Text>
                    </View>
                </View>
            </View>

            {/* Period Selector */}
            <View style={styles.periodSelector}>
                <TouchableOpacity
                    style={[styles.periodButton, period === '7days' && styles.periodButtonActive]}
                    onPress={() => setPeriod('7days')}
                >
                    <Text style={[styles.periodText, period === '7days' && styles.periodTextActive]}>
                        7 jours
                    </Text>
                </TouchableOpacity>
                <TouchableOpacity
                    style={[styles.periodButton, period === '30days' && styles.periodButtonActive]}
                    onPress={() => setPeriod('30days')}
                >
                    <Text style={[styles.periodText, period === '30days' && styles.periodTextActive]}>
                        30 jours
                    </Text>
                </TouchableOpacity>
                <TouchableOpacity
                    style={[styles.periodButton, period === 'historic' && styles.periodButtonActive]}
                    onPress={() => setPeriod('historic')}
                >
                    <Text style={[styles.periodText, period === 'historic' && styles.periodTextActive]}>
                        Historique
                    </Text>
                </TouchableOpacity>
            </View>

            {/* Summary Cards */}
            <View style={styles.summaryContainer}>
                <View style={[styles.summaryCard, styles.creditCard]}>
                    <Text style={styles.summaryLabel}>Total Crédits</Text>
                    <Text style={styles.summaryValue}>{formatMAD(getTotalCredits())}</Text>
                    <View style={styles.summaryIconContainer}>
                        <Text style={styles.summaryIcon}>📈</Text>
                    </View>
                </View>

                <View style={[styles.summaryCard, styles.debitCard]}>
                    <Text style={styles.summaryLabel}>Total Débits</Text>
                    <Text style={styles.summaryValue}>{formatMAD(getTotalDebits())}</Text>
                    <View style={styles.summaryIconContainer}>
                        <Text style={styles.summaryIcon}>📉</Text>
                    </View>
                </View>
            </View>

            {/* Solde Final */}
            <View style={styles.soldeCard}>
                <Text style={styles.soldeLabel}>Solde Final</Text>
                <Text style={[styles.soldeValue, getSoldeFinal() >= 0 ? styles.positive : styles.negative]}>
                    {formatMAD(getSoldeFinal())}
                </Text>
            </View>

            {/* Transactions List */}
            {fluxData.length > 0 ? (
                <View style={styles.transactionsList}>
                    <Text style={styles.transactionsTitle}>Dernières transactions</Text>
                    {fluxData.slice(-5).reverse().map((item, index) => (
                        <View key={index} style={styles.transactionItem}>
                            <View style={styles.transactionMonth}>
                                <Text style={styles.transactionMonthText}>{item.mois}</Text>
                            </View>
                            <View style={styles.transactionValues}>
                                <View style={styles.transactionRow}>
                                    <Text style={styles.transactionCredit}>
                                        +{formatMAD(item.credits)}
                                    </Text>
                                    <Text style={styles.transactionDebit}>
                                        -{formatMAD(Math.abs(item.debits))}
                                    </Text>
                                </View>
                                <Text style={[styles.transactionSolde, item.solde >= 0 ? styles.positive : styles.negative]}>
                                    Solde: {formatMAD(item.solde)}
                                </Text>
                            </View>
                        </View>
                    ))}
                </View>
            ) : (
                <View style={styles.emptyState}>
                    <Text style={styles.emptyIcon}>📊</Text>
                    <Text style={styles.emptyText}>Aucune transaction disponible</Text>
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
        borderWidth: 1,
        borderColor: '#f1f5f9',
    },
    loadingContainer: {
        padding: 50,
        alignItems: 'center',
        justifyContent: 'center',
        backgroundColor: '#ffffff',
        borderRadius: 20,
    },
    loadingText: {
        marginTop: 16,
        fontSize: 15,
        color: '#64748b',
        fontWeight: '500',
    },
    errorContainer: {
        padding: 50,
        alignItems: 'center',
        justifyContent: 'center',
        backgroundColor: '#fef2f2',
        borderRadius: 20,
        borderWidth: 1,
        borderColor: '#fecaca',
    },
    errorIcon: {
        fontSize: 52,
        marginBottom: 16,
    },
    errorText: {
        fontSize: 15,
        color: '#ef4444',
        textAlign: 'center',
        marginBottom: 16,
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
    },
    iconContainer: {
        width: 56,
        height: 56,
        backgroundColor: '#d1fae5',
        borderRadius: 16,
        justifyContent: 'center',
        alignItems: 'center',
        marginRight: 14,
        shadowColor: '#10b981',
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
    periodSelector: {
        flexDirection: 'row',
        marginBottom: 20,
        backgroundColor: '#f1f5f9',
        borderRadius: 12,
        padding: 6,
    },
    periodButton: {
        flex: 1,
        paddingVertical: 10,
        paddingHorizontal: 14,
        borderRadius: 8,
        alignItems: 'center',
    },
    periodButtonActive: {
        backgroundColor: '#10b981',
        shadowColor: '#10b981',
        shadowOffset: { width: 0, height: 2 },
        shadowOpacity: 0.3,
        shadowRadius: 4,
        elevation: 2,
    },
    periodText: {
        fontSize: 14,
        fontWeight: '700',
        color: '#64748b',
    },
    periodTextActive: {
        color: '#ffffff',
    },
    summaryContainer: {
        flexDirection: 'row',
        marginBottom: 20,
        gap: 14,
    },
    summaryCard: {
        flex: 1,
        padding: 18,
        borderRadius: 16,
        position: 'relative',
        shadowColor: '#000',
        shadowOffset: { width: 0, height: 3 },
        shadowOpacity: 0.1,
        shadowRadius: 6,
        elevation: 3,
    },
    creditCard: {
        backgroundColor: '#dbeafe',
        borderLeftWidth: 4,
        borderLeftColor: '#3b82f6',
    },
    debitCard: {
        backgroundColor: '#fee2e2',
        borderLeftWidth: 4,
        borderLeftColor: '#ef4444',
    },
    summaryLabel: {
        fontSize: 13,
        color: '#64748b',
        marginBottom: 10,
        fontWeight: '600',
        textTransform: 'uppercase',
        letterSpacing: 0.5,
    },
    summaryValue: {
        fontSize: 22,
        fontWeight: '800',
        color: '#0f172a',
        letterSpacing: -0.5,
    },
    summaryIconContainer: {
        position: 'absolute',
        top: 14,
        right: 14,
    },
    summaryIcon: {
        fontSize: 26,
        opacity: 0.7,
    },
    soldeCard: {
        backgroundColor: '#f0fdf4',
        padding: 24,
        borderRadius: 16,
        marginBottom: 20,
        alignItems: 'center',
        borderWidth: 2,
        borderColor: '#10b981',
        shadowColor: '#10b981',
        shadowOffset: { width: 0, height: 4 },
        shadowOpacity: 0.15,
        shadowRadius: 8,
        elevation: 4,
    },
    soldeLabel: {
        fontSize: 15,
        color: '#64748b',
        marginBottom: 10,
        fontWeight: '700',
        textTransform: 'uppercase',
        letterSpacing: 0.8,
    },
    soldeValue: {
        fontSize: 32,
        fontWeight: '900',
        letterSpacing: -1,
    },
    positive: {
        color: '#10b981',
    },
    negative: {
        color: '#ef4444',
    },
    transactionsList: {
        marginTop: 12,
    },
    transactionsTitle: {
        fontSize: 16,
        fontWeight: '800',
        color: '#0f172a',
        marginBottom: 16,
        letterSpacing: 0.3,
    },
    transactionItem: {
        flexDirection: 'row',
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
    transactionMonth: {
        width: 80,
        justifyContent: 'center',
        borderRightWidth: 2,
        borderRightColor: '#f1f5f9',
        marginRight: 14,
    },
    transactionMonthText: {
        fontSize: 13,
        fontWeight: '700',
        color: '#64748b',
        textTransform: 'uppercase',
        letterSpacing: 0.3,
    },
    transactionValues: {
        flex: 1,
    },
    transactionRow: {
        flexDirection: 'row',
        justifyContent: 'space-between',
        marginBottom: 6,
    },
    transactionCredit: {
        fontSize: 15,
        fontWeight: '700',
        color: '#10b981',
        letterSpacing: 0.2,
    },
    transactionDebit: {
        fontSize: 15,
        fontWeight: '700',
        color: '#ef4444',
        letterSpacing: 0.2,
    },
    transactionSolde: {
        fontSize: 14,
        fontWeight: '700',
        letterSpacing: 0.2,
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

export default FluxTresorerie;
