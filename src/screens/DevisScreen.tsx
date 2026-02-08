import React, { useEffect, useMemo, useState } from 'react';
import {
    ActivityIndicator,
    FlatList,
    Modal,
    RefreshControl,
    SafeAreaView,
    StyleSheet,
    Text,
    TextInput,
    TouchableOpacity,
    View,
    Platform,
    Alert,
} from 'react-native';
import { useFocusEffect } from '@react-navigation/native';
import { WebView } from 'react-native-webview';
import ReactNativeBlobUtil from 'react-native-blob-util';
import { check, request, PERMISSIONS, RESULTS } from 'react-native-permissions';
import { useAuth } from '../contexts/AuthContext';
import { DevisItem, DevisService } from '../services/DevisService';

const DevisScreen: React.FC = () => {
    const { state } = useAuth();
    const entrepriseId = state.userData?.entreprise_id?.toString() || '';

    const [devis, setDevis] = useState<DevisItem[]>([]);
    const [loading, setLoading] = useState(true);
    const [refreshing, setRefreshing] = useState(false);
    const [search, setSearch] = useState('');
    const [error, setError] = useState<string | null>(null);
    const [showPdfModal, setShowPdfModal] = useState(false);
    const [pdfUrl, setPdfUrl] = useState<string | null>(null);
    const [viewerUrl, setViewerUrl] = useState<string | null>(null);
    const [loadingPdf, setLoadingPdf] = useState(false);

    const loadDevis = async () => {
        if (!entrepriseId) {
            setError('Entreprise non trouvée');
            setLoading(false);
            return;
        }

        try {
            setError(null);
            const data = await DevisService.getDevis(entrepriseId);
            setDevis(data);
        } catch (err: any) {
            setError(err?.message || 'Erreur lors du chargement');
        } finally {
            setLoading(false);
        }
    };

    const onRefresh = async () => {
        setRefreshing(true);
        await loadDevis();
        setRefreshing(false);
    };

    useEffect(() => {
        loadDevis();
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [entrepriseId]);

    // Close PDF modal when navigating away
    useFocusEffect(
        React.useCallback(() => {
            return () => {
                setShowPdfModal(false);
                setPdfUrl(null);
                setViewerUrl(null);
            };
        }, []),
    );

    const filtered = useMemo(() => {
        const term = search.trim().toLowerCase();
        if (!term) return devis;
        return devis.filter((item) => {
            return (
                item.numero?.toLowerCase().includes(term) ||
                item.client?.toLowerCase().includes(term) ||
                item.statut?.toLowerCase().includes(term)
            );
        });
    }, [devis, search]);

    const downloadPdf = async () => {
        if (!pdfUrl) return;

        try {
            // Request storage permission
            if (Platform.OS === 'android') {
                const androidVersion = Platform.Version as number;
                let permission;

                if (androidVersion >= 33) {
                    permission = PERMISSIONS.ANDROID.READ_MEDIA_IMAGES;
                } else {
                    permission = PERMISSIONS.ANDROID.WRITE_EXTERNAL_STORAGE;
                }

                const result = await request(permission);

                if (result !== RESULTS.GRANTED && result !== RESULTS.LIMITED) {
                    Alert.alert(
                        'Permission refusée',
                        'Permission de stockage requise pour télécharger le PDF. Veuillez activer dans les paramètres.',
                    );
                    return;
                }
            }

            const { dirs } = ReactNativeBlobUtil.fs;
            const dirToSave = Platform.OS === 'ios' ? dirs.DocumentDir : dirs.DownloadDir;
            const fileName = `devis_${Date.now()}.pdf`;
            const filePath = `${dirToSave}/${fileName}`;

            Alert.alert('Téléchargement', 'Téléchargement en cours...');

            await ReactNativeBlobUtil.config({
                fileCache: true,
                path: filePath,
                addAndroidDownloads: {
                    useDownloadManager: true,
                    notification: true,
                    path: filePath,
                    description: 'Téléchargement du PDF',
                    mime: 'application/pdf',
                },
            }).fetch('GET', pdfUrl);

            Alert.alert('Succès', `PDF téléchargé: ${fileName}`);
        } catch (error) {
            console.error('Download error:', error);
            Alert.alert('Erreur', 'Impossible de télécharger le PDF');
        }
    };

    const handleOpenPdf = async (item: DevisItem) => {
        setLoadingPdf(true);
        setShowPdfModal(true);
        setPdfUrl(null);
        setViewerUrl(null);

        try {
            const url = await DevisService.getPdfUrl(item.id, entrepriseId);
            console.log('🔍 Devis PDF URL:', url);
            if (url) {
                setPdfUrl(url);
                // Use Google Docs Viewer for better PDF support on Android
                const viewer = `https://docs.google.com/gview?embedded=true&url=${encodeURIComponent(url)}`;
                setViewerUrl(viewer);
            } else {
                setError('PDF non disponible - le PDF n\'a pas encore été généré pour ce devis');
                setShowPdfModal(false);
            }
        } catch (err: any) {
            console.error('❌ Erreur PDF devis:', err);
            setError(err?.message || 'Erreur lors du chargement du PDF');
            setShowPdfModal(false);
        } finally {
            setLoadingPdf(false);
        }
    };

    const getStatusColor = (statut: string) => {
        const s = statut.toLowerCase();
        if (s.includes('payé') || s.includes('accepté')) return '#10b981';
        if (s.includes('attente') || s.includes('en cours')) return '#f59e0b';
        if (s.includes('annulé') || s.includes('rejeté')) return '#ef4444';
        return '#64748b';
    };

    const renderItem = ({ item }: { item: DevisItem }) => (
        <TouchableOpacity style={styles.card} activeOpacity={0.7} onPress={() => handleOpenPdf(item)}>
            <View style={styles.cardHeader}>
                <View style={styles.cardHeaderLeft}>
                    <Text style={styles.cardNumber}>#{item.numero}</Text>
                    <View style={[styles.statusBadge, { backgroundColor: getStatusColor(item.statut) + '20' }]}>
                        <View style={[styles.statusDot, { backgroundColor: getStatusColor(item.statut) }]} />
                        <Text style={[styles.statusText, { color: getStatusColor(item.statut) }]}>
                            {item.statut || '—'}
                        </Text>
                    </View>
                </View>
                <Text style={styles.cardIcon}>📄</Text>
            </View>
            <Text style={styles.clientName}>{item.client || 'Client inconnu'}</Text>
            {item.intitule && <Text style={styles.intitule} numberOfLines={1}>{item.intitule}</Text>}
            <View style={styles.divider} />
            <View style={styles.detailsRow}>
                <View style={styles.detailItem}>
                    <Text style={styles.detailLabel}>Date</Text>
                    <Text style={styles.detailValue}>{item.date || '—'}</Text>
                </View>
                <View style={styles.detailItem}>
                    <Text style={styles.detailLabel}>Total TTC</Text>
                    <Text style={styles.priceValue}>{(item.montantTTC ?? 0).toFixed(2)} MAD</Text>
                </View>
            </View>
        </TouchableOpacity>
    );

    return (
        <SafeAreaView style={styles.container}>
            <View style={styles.header}>
                <Text style={styles.title}>Devis</Text>
                <TextInput
                    value={search}
                    onChangeText={setSearch}
                    placeholder="Rechercher par client, numéro, statut"
                    placeholderTextColor="#94a3b8"
                    style={styles.search}
                />
            </View>

            {loading ? (
                <View style={styles.center}>
                    <ActivityIndicator size="large" color="#3b82f6" />
                </View>
            ) : error ? (
                <View style={styles.center}>
                    <Text style={styles.errorText}>{error}</Text>
                    <TouchableOpacity style={styles.retryButton} onPress={loadDevis}>
                        <Text style={styles.retryText}>Réessayer</Text>
                    </TouchableOpacity>
                </View>
            ) : (
                <FlatList
                    data={filtered}
                    keyExtractor={(item) => item.id}
                    renderItem={renderItem}
                    contentContainerStyle={styles.list}
                    refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} />}
                    ListEmptyComponent={
                        <View style={styles.center}>
                            <Text style={styles.emptyText}>Aucun devis trouvé</Text>
                        </View>
                    }
                />
            )}

            <Modal visible={showPdfModal} animationType="slide" onRequestClose={() => setShowPdfModal(false)}>
                <SafeAreaView style={styles.pdfModal}>
                    <View style={styles.pdfHeader}>
                        <Text style={styles.pdfTitle}>Aperçu du devis</Text>
                        <TouchableOpacity onPress={() => setShowPdfModal(false)} style={styles.closeButton}>
                            <Text style={styles.closeButtonText}>✕</Text>
                        </TouchableOpacity>
                    </View>
                    {loadingPdf || !viewerUrl ? (
                        <View style={styles.pdfLoading}>
                            <ActivityIndicator size="large" color="#3b82f6" />
                            <Text style={styles.pdfLoadingText}>Chargement du PDF...</Text>
                        </View>
                    ) : (
                        <WebView
                            source={{ uri: viewerUrl }}
                            style={styles.webview}
                            javaScriptEnabled={true}
                            domStorageEnabled={true}
                            allowFileAccess={true}
                            mixedContentMode="always"
                            renderLoading={() => (
                                <View style={styles.pdfLoading}>
                                    <ActivityIndicator size="large" color="#3b82f6" />
                                </View>
                            )}
                            onError={(syntheticEvent) => {
                                const { nativeEvent } = syntheticEvent;
                                console.error('WebView error:', nativeEvent);
                            }}
                        />
                    )}
                    {pdfUrl && (
                        <View style={styles.pdfActions}>
                            <TouchableOpacity
                                style={styles.downloadButton}
                                onPress={downloadPdf}
                            >
                                <Text style={styles.downloadText}>📥 Télécharger PDF</Text>
                            </TouchableOpacity>
                        </View>
                    )}
                </SafeAreaView>
            </Modal>
        </SafeAreaView>
    );
};

const styles = StyleSheet.create({
    container: {
        flex: 1,
        backgroundColor: '#f8fafc',
    },
    header: {
        padding: 16,
        backgroundColor: '#ffffff',
        borderBottomWidth: 1,
        borderBottomColor: '#e2e8f0',
    },
    title: {
        fontSize: 24,
        fontWeight: '800',
        color: '#0f172a',
        marginBottom: 12,
    },
    search: {
        height: 48,
        borderRadius: 12,
        borderWidth: 1,
        borderColor: '#e2e8f0',
        paddingHorizontal: 16,
        color: '#0f172a',
        backgroundColor: '#f8fafc',
        fontSize: 15,
    },
    list: {
        padding: 16,
        paddingBottom: 32,
    },
    card: {
        backgroundColor: '#ffffff',
        borderRadius: 16,
        padding: 18,
        marginBottom: 14,
        borderWidth: 1,
        borderColor: '#e2e8f0',
        shadowColor: '#000',
        shadowOffset: { width: 0, height: 2 },
        shadowOpacity: 0.05,
        shadowRadius: 8,
        elevation: 2,
    },
    cardHeader: {
        flexDirection: 'row',
        alignItems: 'flex-start',
        justifyContent: 'space-between',
        marginBottom: 12,
    },
    cardHeaderLeft: {
        flex: 1,
        flexDirection: 'row',
        alignItems: 'center',
        gap: 10,
    },
    cardNumber: {
        fontSize: 15,
        fontWeight: '700',
        color: '#3b82f6',
    },
    cardIcon: {
        fontSize: 24,
    },
    statusBadge: {
        flexDirection: 'row',
        alignItems: 'center',
        paddingHorizontal: 10,
        paddingVertical: 5,
        borderRadius: 12,
        gap: 6,
    },
    statusDot: {
        width: 6,
        height: 6,
        borderRadius: 3,
    },
    statusText: {
        fontSize: 11,
        fontWeight: '700',
        textTransform: 'uppercase',
        letterSpacing: 0.5,
    },
    clientName: {
        fontSize: 16,
        fontWeight: '700',
        color: '#0f172a',
        marginBottom: 4,
    },
    intitule: {
        fontSize: 13,
        color: '#64748b',
        marginBottom: 12,
    },
    divider: {
        height: 1,
        backgroundColor: '#f1f5f9',
        marginVertical: 12,
    },
    detailsRow: {
        flexDirection: 'row',
        justifyContent: 'space-between',
    },
    detailItem: {
        flex: 1,
    },
    detailLabel: {
        fontSize: 11,
        color: '#94a3b8',
        fontWeight: '600',
        textTransform: 'uppercase',
        letterSpacing: 0.5,
        marginBottom: 4,
    },
    detailValue: {
        fontSize: 13,
        color: '#475569',
        fontWeight: '600',
    },
    priceValue: {
        fontSize: 15,
        color: '#0f172a',
        fontWeight: '800',
        textAlign: 'right',
    },
    center: {
        flex: 1,
        alignItems: 'center',
        justifyContent: 'center',
        padding: 24,
    },
    errorText: {
        color: '#dc2626',
        fontWeight: '700',
        marginBottom: 12,
        textAlign: 'center',
        fontSize: 14,
    },
    retryButton: {
        paddingHorizontal: 20,
        paddingVertical: 12,
        backgroundColor: '#3b82f6',
        borderRadius: 12,
    },
    retryText: {
        color: '#ffffff',
        fontWeight: '700',
        fontSize: 14,
    },
    emptyText: {
        color: '#64748b',
        fontWeight: '600',
        fontSize: 15,
    },
    pdfModal: {
        flex: 1,
        backgroundColor: '#ffffff',
    },
    pdfHeader: {
        flexDirection: 'row',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: 16,
        borderBottomWidth: 1,
        borderBottomColor: '#e2e8f0',
        backgroundColor: '#ffffff',
    },
    pdfTitle: {
        fontSize: 18,
        fontWeight: '700',
        color: '#0f172a',
    },
    closeButton: {
        width: 36,
        height: 36,
        borderRadius: 18,
        backgroundColor: '#f1f5f9',
        justifyContent: 'center',
        alignItems: 'center',
    },
    closeButtonText: {
        fontSize: 18,
        color: '#64748b',
        fontWeight: '700',
    },
    webview: {
        flex: 1,
    },
    pdfLoading: {
        flex: 1,
        justifyContent: 'center',
        alignItems: 'center',
        gap: 12,
    },
    pdfLoadingText: {
        color: '#64748b',
        fontSize: 14,
        fontWeight: '600',
    },
    pdfActions: {
        padding: 16,
        borderTopWidth: 1,
        borderTopColor: '#e2e8f0',
        backgroundColor: '#ffffff',
    },
    downloadButton: {
        backgroundColor: '#0f172a',
        borderRadius: 12,
        paddingVertical: 12,
        alignItems: 'center',
    },
    downloadText: {
        color: '#ffffff',
        fontWeight: '700',
        fontSize: 14,
    },
});

export default DevisScreen;
