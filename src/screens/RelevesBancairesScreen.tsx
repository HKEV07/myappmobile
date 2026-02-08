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
import { ReleveItem, ReleveService } from '../services/ReleveService';

const RelevesBancairesScreen: React.FC = () => {
    const { state } = useAuth();
    const entrepriseId = state.userData?.entreprise_id?.toString() || '';

    const [releves, setReleves] = useState<ReleveItem[]>([]);
    const [loading, setLoading] = useState(true);
    const [refreshing, setRefreshing] = useState(false);
    const [search, setSearch] = useState('');
    const [error, setError] = useState<string | null>(null);
    const [showPdfModal, setShowPdfModal] = useState(false);
    const [pdfUrl, setPdfUrl] = useState<string | null>(null);
    const [viewerUrl, setViewerUrl] = useState<string | null>(null);
    const [loadingPdf, setLoadingPdf] = useState(false);

    const loadReleves = async () => {
        if (!entrepriseId) {
            setError('Entreprise non trouvée');
            setLoading(false);
            return;
        }

        try {
            setError(null);
            const data = await ReleveService.getReleves(entrepriseId);
            setReleves(data);
        } catch (err: any) {
            setError(err?.message || 'Erreur lors du chargement');
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        loadReleves();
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
        await loadReleves();
        setRefreshing(false);
    };

    const filtered = useMemo(() => {
        if (!search.trim()) return releves;
        const query = search.toLowerCase();
        return releves.filter((item) => {
            return (
                item.compte_nom?.toLowerCase().includes(query) ||
                item.compte_id?.toLowerCase().includes(query) ||
                item.date_debut?.toLowerCase().includes(query) ||
                item.date_fin?.toLowerCase().includes(query)
            );
        });
    }, [releves, search]);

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
            const fileName = `releve_${Date.now()}.pdf`;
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

    const handleOpenPdf = async (item: ReleveItem) => {
        if (!item.pdf_url) {
            setError('PDF non disponible pour ce relevé bancaire');
            return;
        }

        setLoadingPdf(true);
        setShowPdfModal(true);
        setPdfUrl(null);
        setViewerUrl(null);

        try {
            const url = await ReleveService.getPdfUrl(item.id, item.pdf_url);
            console.log('🔍 Relevé PDF URL:', url);
            if (url) {
                setPdfUrl(url);
                const viewer = `https://docs.google.com/gview?embedded=true&url=${encodeURIComponent(url)}`;
                setViewerUrl(viewer);
            } else {
                setError('PDF non disponible - le PDF n\'a pas pu être chargé');
                setShowPdfModal(false);
            }
        } catch (err: any) {
            console.error('❌ Erreur PDF relevé:', err);
            setError(err?.message || 'Erreur lors du chargement du PDF');
            setShowPdfModal(false);
        } finally {
            setLoadingPdf(false);
        }
    };

    const formatCurrency = (amount: number) => {
        return amount?.toFixed(2) || '0.00';
    };

    const renderItem = ({ item }: { item: ReleveItem }) => (
        <TouchableOpacity style={styles.card} activeOpacity={0.7} onPress={() => handleOpenPdf(item)}>
            <View style={styles.cardHeader}>
                <View style={styles.cardHeaderLeft}>
                    <Text style={styles.cardIcon}>🏦</Text>
                    <View>
                        <Text style={styles.compteName}>{item.compte_nom || `Compte ${item.compte_id}`}</Text>
                        <Text style={styles.dateRange}>
                            {item.date_debut} → {item.date_fin}
                        </Text>
                    </View>
                </View>
            </View>
            <View style={styles.cardBody}>
                <View style={styles.soldeRow}>
                    <Text style={styles.soldeLabel}>Solde initial:</Text>
                    <Text style={[styles.soldeValue, item.solde_initial >= 0 ? styles.positive : styles.negative]}>
                        {formatCurrency(item.solde_initial)} MAD
                    </Text>
                </View>
                <View style={styles.soldeRow}>
                    <Text style={styles.soldeLabel}>Solde final:</Text>
                    <Text style={[styles.soldeValue, item.solde_final >= 0 ? styles.positive : styles.negative]}>
                        {formatCurrency(item.solde_final)} MAD
                    </Text>
                </View>
                {item.nb_mouvements !== undefined && (
                    <Text style={styles.mouvements}>
                        {item.nb_mouvements} mouvement{item.nb_mouvements !== 1 ? 's' : ''}
                    </Text>
                )}
            </View>
        </TouchableOpacity>
    );

    return (
        <SafeAreaView style={styles.container}>
            <View style={styles.header}>
                <Text style={styles.title}>Relevés bancaires</Text>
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
                            <Text style={styles.emptyText}>Aucun relevé bancaire trouvé</Text>
                        </View>
                    }
                />
            )}

            <Modal visible={showPdfModal} animationType="slide" onRequestClose={() => setShowPdfModal(false)}>
                <SafeAreaView style={styles.pdfModal}>
                    <View style={styles.pdfHeader}>
                        <Text style={styles.pdfTitle}>Relevé bancaire</Text>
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
        marginBottom: 12,
    },
    cardHeaderLeft: {
        flexDirection: 'row',
        alignItems: 'center',
        gap: 12,
    },
    cardIcon: {
        fontSize: 32,
    },
    compteName: {
        fontSize: 16,
        fontWeight: '700',
        color: '#0f172a',
    },
    dateRange: {
        fontSize: 13,
        color: '#64748b',
        marginTop: 2,
    },
    cardBody: {
        gap: 8,
    },
    soldeRow: {
        flexDirection: 'row',
        justifyContent: 'space-between',
        alignItems: 'center',
    },
    soldeLabel: {
        fontSize: 14,
        color: '#64748b',
    },
    soldeValue: {
        fontSize: 15,
        fontWeight: '600',
    },
    positive: {
        color: '#10b981',
    },
    negative: {
        color: '#ef4444',
    },
    mouvements: {
        fontSize: 12,
        color: '#94a3b8',
        marginTop: 4,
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

export default RelevesBancairesScreen;
