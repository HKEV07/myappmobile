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
import { VenteItem, VenteService } from '../services/VenteService';

const VentesScreen: React.FC = () => {
    const { state } = useAuth();
    const entrepriseId = state.userData?.entreprise_id?.toString() || '';

    const [ventes, setVentes] = useState<VenteItem[]>([]);
    const [loading, setLoading] = useState(true);
    const [refreshing, setRefreshing] = useState(false);
    const [search, setSearch] = useState('');
    const [error, setError] = useState<string | null>(null);
    const [showPdfModal, setShowPdfModal] = useState(false);
    const [pdfUrl, setPdfUrl] = useState<string | null>(null);
    const [viewerUrl, setViewerUrl] = useState<string | null>(null);
    const [loadingPdf, setLoadingPdf] = useState(false);

    const loadVentes = async () => {
        if (!entrepriseId) {
            setError('Entreprise non trouvée');
            setLoading(false);
            return;
        }

        try {
            setError(null);
            const data = await VenteService.getVentes(entrepriseId);
            setVentes(data);
        } catch (err: any) {
            setError(err?.message || 'Erreur lors du chargement');
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        loadVentes();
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

    const onRefresh = async () => {
        setRefreshing(true);
        await loadVentes();
        setRefreshing(false);
    };

    const filtered = useMemo(() => {
        if (!search.trim()) return ventes;
        const query = search.toLowerCase();
        return ventes.filter((item) => {
            return (
                item.numero?.toLowerCase().includes(query) ||
                item.client?.toLowerCase().includes(query) ||
                item.statut?.toLowerCase().includes(query)
            );
        });
    }, [ventes, search]);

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
                        'Permission de stockage requise. Veuillez activer dans les paramètres.',
                    );
                    return;
                }
            }

            const { dirs } = ReactNativeBlobUtil.fs;
            const dirToSave = Platform.OS === 'ios' ? dirs.DocumentDir : dirs.DownloadDir;
            const fileName = `vente_${Date.now()}.pdf`;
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

    const handleOpenPdf = async (item: VenteItem) => {
        if (!item.pdf_url) {
            setError('PDF non disponible pour cette vente');
            return;
        }

        setLoadingPdf(true);
        setShowPdfModal(true);
        setPdfUrl(null);
        setViewerUrl(null);

        try {
            const url = await VenteService.getPdfUrl(item.id, item.pdf_url);
            console.log('🔍 Vente PDF URL:', url);
            if (url) {
                setPdfUrl(url);
                const viewer = `https://docs.google.com/gview?embedded=true&url=${encodeURIComponent(url)}`;
                setViewerUrl(viewer);
            } else {
                setError('PDF non disponible - le PDF n\'a pas pu être chargé');
                setShowPdfModal(false);
            }
        } catch (err: any) {
            console.error('❌ Erreur PDF vente:', err);
            setError(err?.message || 'Erreur lors du chargement du PDF');
            setShowPdfModal(false);
        } finally {
            setLoadingPdf(false);
        }
    };

    const getStatusColor = (statut: string) => {
        const s = statut?.toLowerCase() || '';
        if (s.includes('payé') || s.includes('validé')) return '#10b981';
        if (s.includes('attente') || s.includes('en cours')) return '#f59e0b';
        if (s.includes('annulé')) return '#ef4444';
        return '#64748b';
    };

    const renderItem = ({ item }: { item: VenteItem }) => (
        <TouchableOpacity style={styles.card} activeOpacity={0.7} onPress={() => handleOpenPdf(item)}>
            <View style={styles.cardHeader}>
                <View style={styles.cardHeaderLeft}>
                    <Text style={styles.cardNumber}>#{item.numero}</Text>
                    {item.statut && (
                        <View style={[styles.statusBadge, { backgroundColor: getStatusColor(item.statut) + '20' }]}>
                            <View style={[styles.statusDot, { backgroundColor: getStatusColor(item.statut) }]} />
                            <Text style={[styles.statusText, { color: getStatusColor(item.statut) }]}>
                                {item.statut}
                            </Text>
                        </View>
                    )}
                </View>
                <Text style={styles.cardIcon}>💰</Text>
            </View>
            <Text style={styles.clientName}>{item.client || 'Client inconnu'}</Text>
            <View style={styles.cardFooter}>
                <Text style={styles.date}>{item.date || '—'}</Text>
                <Text style={styles.amount}>{item.montant_ttc?.toFixed(2) || '0.00'} MAD</Text>
            </View>
        </TouchableOpacity>
    );

    return (
        <SafeAreaView style={styles.container}>
            <View style={styles.header}>
                <Text style={styles.title}>Ventes</Text>
                <TextInput
                    style={styles.search}
                    placeholder="Rechercher..."
                    placeholderTextColor="#94a3b8"
                    value={search}
                    onChangeText={setSearch}
                />
            </View>

            {error && (
                <View style={styles.errorContainer}>
                    <Text style={styles.errorText}>⚠️ {error}</Text>
                </View>
            )}

            {loading ? (
                <View style={styles.center}>
                    <ActivityIndicator size="large" color="#3b82f6" />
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
                            <Text style={styles.emptyText}>Aucune vente trouvée</Text>
                        </View>
                    }
                />
            )}

            <Modal visible={showPdfModal} animationType="slide" onRequestClose={() => setShowPdfModal(false)}>
                <SafeAreaView style={styles.pdfModal}>
                    <View style={styles.pdfHeader}>
                        <Text style={styles.pdfTitle}>Aperçu de la vente</Text>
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
                            startInLoadingState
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
        gap: 8,
    },
    cardNumber: {
        fontSize: 16,
        fontWeight: '700',
        color: '#0f172a',
    },
    statusBadge: {
        flexDirection: 'row',
        alignItems: 'center',
        paddingVertical: 4,
        paddingHorizontal: 10,
        borderRadius: 12,
        gap: 4,
    },
    statusDot: {
        width: 6,
        height: 6,
        borderRadius: 3,
    },
    statusText: {
        fontSize: 12,
        fontWeight: '600',
    },
    cardIcon: {
        fontSize: 24,
    },
    clientName: {
        fontSize: 15,
        fontWeight: '600',
        color: '#475569',
        marginBottom: 10,
    },
    cardFooter: {
        flexDirection: 'row',
        justifyContent: 'space-between',
        alignItems: 'center',
    },
    date: {
        fontSize: 13,
        color: '#64748b',
    },
    amount: {
        fontSize: 16,
        fontWeight: '700',
        color: '#0f172a',
    },
    center: {
        flex: 1,
        justifyContent: 'center',
        alignItems: 'center',
    },
    emptyText: {
        fontSize: 16,
        color: '#64748b',
    },
    errorContainer: {
        backgroundColor: '#fee2e2',
        padding: 12,
        margin: 16,
        borderRadius: 8,
    },
    errorText: {
        color: '#dc2626',
        fontSize: 14,
    },
    pdfModal: {
        flex: 1,
        backgroundColor: '#ffffff',
    },
    pdfHeader: {
        flexDirection: 'row',
        justifyContent: 'space-between',
        alignItems: 'center',
        padding: 16,
        borderBottomWidth: 1,
        borderBottomColor: '#e2e8f0',
    },
    pdfTitle: {
        fontSize: 18,
        fontWeight: '700',
        color: '#0f172a',
    },
    closeButton: {
        width: 32,
        height: 32,
        borderRadius: 16,
        backgroundColor: '#f1f5f9',
        justifyContent: 'center',
        alignItems: 'center',
    },
    closeButtonText: {
        fontSize: 18,
        color: '#64748b',
    },
    pdfLoading: {
        flex: 1,
        justifyContent: 'center',
        alignItems: 'center',
        gap: 12,
    },
    pdfLoadingText: {
        fontSize: 14,
        color: '#64748b',
    },
    webview: {
        flex: 1,
    },
    pdfActions: {
        padding: 16,
        borderTopWidth: 1,
        borderTopColor: '#e2e8f0',
    },
    downloadButton: {
        backgroundColor: '#3b82f6',
        paddingVertical: 12,
        borderRadius: 8,
        alignItems: 'center',
    },
    downloadText: {
        color: '#ffffff',
        fontSize: 16,
        fontWeight: '600',
    },
});

export default VentesScreen;
