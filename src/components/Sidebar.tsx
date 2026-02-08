import React, { useEffect, useState } from 'react';
import {
    View,
    Text,
    TouchableOpacity,
    ScrollView,
    StyleSheet,
    Modal,
    SafeAreaView,
    Animated,
    Dimensions,
} from 'react-native';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../contexts/AuthContext';
import { useLanguage } from '../contexts/LanguageContext';

interface SidebarProps {
    visible: boolean;
    onClose: () => void;
    navigation: any;
}

const sidebarTranslateX = new Animated.Value(-Dimensions.get('window').width);

const Sidebar: React.FC<SidebarProps> = ({ visible, onClose, navigation }) => {
    const { state, logout } = useAuth();
    const { t } = useTranslation();
    const { currentLanguage, changeLanguage, supportedLanguages } = useLanguage();
    const [expandedSections, setExpandedSections] = useState<string[]>(['gestion']);
    const [showLanguageMenu, setShowLanguageMenu] = useState(false);
    const screenWidth = Dimensions.get('window').width;

    useEffect(() => {
        if (visible) {
            sidebarTranslateX.setValue(-screenWidth);
            Animated.timing(sidebarTranslateX, {
                toValue: 0,
                duration: 260,
                useNativeDriver: true,
            }).start();
        } else {
            Animated.timing(sidebarTranslateX, {
                toValue: -screenWidth,
                duration: 200,
                useNativeDriver: true,
            }).start();
        }
    }, [screenWidth, visible]);

    const toggleSection = (section: string) => {
        setExpandedSections((prev) =>
            prev.includes(section)
                ? prev.filter((s) => s !== section)
                : [...prev, section]
        );
    };

    const handleLogout = async () => {
        try {
            await logout();
            onClose();
        } catch (error) {
            console.error('Logout error:', error);
        }
    };

    const getInitials = () => {
        const first = state.userData?.first_name?.trim() || '';
        const last = state.userData?.last_name?.trim() || '';
        const initials = `${first.charAt(0)}${last.charAt(0)}`.toUpperCase();
        return initials || 'U';
    };

    const menuItems = [
        {
            id: 'gestion',
            title: t('sidebar.home'),
            icon: '📊',
            items: [
                { label: t('dashboard.title'), icon: '📈', screen: 'Dashboard' },
            ],
        },
        {
            id: 'ventes',
            title: t('sidebar.invoices'),
            icon: '💰',
            items: [
                { label: 'Clients', icon: '👥', screen: 'Clients' },
                { label: 'Devis', icon: '📄', screen: 'Devis' },
                { label: t('sidebar.invoices'), icon: '🧾', screen: 'Factures' },
            ],
        },
        {
            id: 'achats',
            title: t('sidebar.expenses'),
            icon: '🛒',
            items: [
                { label: 'Fournisseurs', icon: '🚚', screen: 'Fournisseurs' },
                { label: 'Factures d\'achat', icon: '📝', screen: 'FacturesAchat' },
            ],
        },
        {
            id: 'banque',
            title: t('sidebar.treasury'),
            icon: '🏦',
            items: [
                { label: 'Relevés bancaires', icon: '📑', screen: 'RelevesBancaires' },
                { label: 'Transactions', icon: '💳', screen: 'Transactions' },
            ],
        },
    ];

    return (
        <Modal
            visible={visible}
            animationType="none"
            transparent={false}
            onRequestClose={onClose}
        >
            <SafeAreaView style={styles.modalContainer}>
                <Animated.View style={[styles.sidebar, { transform: [{ translateX: sidebarTranslateX }] }]}>
                    {/* Header */}
                    <View style={styles.header}>
                        <View style={styles.headerTopRow}>
                            <TouchableOpacity onPress={onClose} style={styles.closeButton}>
                                <Text style={styles.closeButtonText}>✕</Text>
                            </TouchableOpacity>
                            <TouchableOpacity onPress={handleLogout} style={styles.topLogoutButton}>
                                <Text style={styles.topLogoutText}>{t('sidebar.logout')}</Text>
                            </TouchableOpacity>
                        </View>

                        <View style={styles.profileCard}>
                            <View style={styles.avatarCircle}>
                                <Text style={styles.avatarText}>{getInitials()}</Text>
                            </View>
                            <View style={styles.profileInfo}>
                                <Text style={styles.profileName}>
                                    {state.userData?.first_name} {state.userData?.last_name}
                                </Text>
                                <Text style={styles.profileSub}>{state.userData?.email}</Text>
                            </View>
                            <Text style={styles.profileChevron}>›</Text>
                        </View>
                    </View>

                    {/* Menu */}
                    <ScrollView style={styles.menuContainer} showsVerticalScrollIndicator={false}>
                        {menuItems.map((section) => (
                            <View key={section.id} style={styles.menuSection}>
                                <TouchableOpacity
                                    style={styles.sectionHeader}
                                    onPress={() => toggleSection(section.id)}
                                >
                                    <View style={styles.sectionHeaderContent}>
                                        <Text style={styles.sectionIcon}>{section.icon}</Text>
                                        <Text style={styles.sectionTitle}>{section.title}</Text>
                                    </View>
                                    <Text style={styles.chevron}>
                                        {expandedSections.includes(section.id) ? '▼' : '▶'}
                                    </Text>
                                </TouchableOpacity>

                                {expandedSections.includes(section.id) && (
                                    <View style={styles.sectionItems}>
                                        {section.items.map((item) => (
                                            <TouchableOpacity
                                                key={item.label}
                                                style={styles.menuItem}
                                                onPress={() => {
                                                    navigation.navigate(item.screen);
                                                    onClose();
                                                }}
                                            >
                                                <Text style={styles.menuItemIcon}>{item.icon}</Text>
                                                <Text style={styles.menuItemLabel}>{item.label}</Text>
                                                <Text style={styles.menuItemChevron}>›</Text>
                                            </TouchableOpacity>
                                        ))}
                                    </View>
                                )}
                            </View>
                        ))}
                    </ScrollView>

                    {/* Footer */}
                    <View style={styles.footer}>
                        {/* Language Selector */}
                        {showLanguageMenu && (
                            <View style={styles.languageMenuAbove}>
                                {supportedLanguages.map((lang) => (
                                    <TouchableOpacity
                                        key={lang.code}
                                        style={[
                                            styles.languageMenuItem,
                                            currentLanguage === lang.code && styles.languageMenuItemActive,
                                        ]}
                                        onPress={async () => {
                                            await changeLanguage(lang.code);
                                            setShowLanguageMenu(false);
                                        }}
                                    >
                                        <Text
                                            style={[
                                                styles.languageMenuItemText,
                                                currentLanguage === lang.code && styles.languageMenuItemTextActive,
                                            ]}
                                        >
                                            {lang.name}
                                        </Text>
                                    </TouchableOpacity>
                                ))}
                            </View>
                        )}
                        <TouchableOpacity
                            style={styles.languageSelector}
                            onPress={() => setShowLanguageMenu(!showLanguageMenu)}
                        >
                            <Text style={styles.languageSelectorIcon}>🌐</Text>
                            <View style={styles.languageSelectorContent}>
                                <Text style={styles.languageSelectorLabel}>{t('sidebar.language')}</Text>
                                <Text style={styles.languageSelectorValue}>
                                    {supportedLanguages.find(lang => lang.code === currentLanguage)?.name}
                                </Text>
                            </View>
                            <Text style={styles.chevron}>▼</Text>
                        </TouchableOpacity>
                    </View>
                </Animated.View>

                {/* Overlay removed for full-screen drawer */}
            </SafeAreaView>
        </Modal>
    );
};

const styles = StyleSheet.create({
    modalContainer: {
        flex: 1,
        flexDirection: 'column',
        backgroundColor: '#ffffff',
    },
    sidebar: {
        flex: 1,
        backgroundColor: '#ffffff',
        shadowColor: 'transparent',
        shadowOffset: { width: 0, height: 0 },
        shadowOpacity: 0,
        shadowRadius: 0,
        elevation: 0,
    },
    header: {
        padding: 20,
        paddingTop: 24,
        backgroundColor: '#ffffff',
        borderBottomWidth: 1,
        borderBottomColor: '#eef2f7',
    },
    headerTopRow: {
        flexDirection: 'row',
        alignItems: 'center',
        justifyContent: 'space-between',
        marginBottom: 16,
    },
    topLogoutButton: {
        paddingHorizontal: 12,
        paddingVertical: 6,
        borderRadius: 16,
        backgroundColor: '#f8fafc',
        borderWidth: 1,
        borderColor: '#e2e8f0',
    },
    topLogoutText: {
        fontSize: 12,
        fontWeight: '700',
        color: '#1f2937',
    },
    profileCard: {
        flexDirection: 'row',
        alignItems: 'center',
        padding: 14,
        borderRadius: 16,
        backgroundColor: '#f8fafc',
        borderWidth: 1,
        borderColor: '#eef2f7',
    },
    avatarCircle: {
        width: 52,
        height: 52,
        borderRadius: 26,
        backgroundColor: '#e2e8f0',
        justifyContent: 'center',
        alignItems: 'center',
        marginRight: 12,
    },
    avatarText: {
        fontSize: 18,
        fontWeight: '800',
        color: '#334155',
    },
    profileInfo: {
        flex: 1,
    },
    profileName: {
        fontSize: 15,
        fontWeight: '700',
        color: '#0f172a',
        marginBottom: 2,
    },
    profileSub: {
        fontSize: 12,
        color: '#64748b',
    },
    profileChevron: {
        fontSize: 20,
        color: '#94a3b8',
        fontWeight: '600',
    },
    headerTitle: {
        fontSize: 24,
        fontWeight: '800',
        color: '#ffffff',
        marginBottom: 8,
        letterSpacing: 0.5,
    },
    headerSubtitle: {
        fontSize: 15,
        fontWeight: '600',
        color: '#bfdbfe',
        marginBottom: 4,
    },
    headerEmail: {
        fontSize: 13,
        color: '#93c5fd',
        fontWeight: '400',
    },
    closeButton: {
        width: 36,
        height: 36,
        borderRadius: 18,
        backgroundColor: '#f1f5f9',
        justifyContent: 'center',
        alignItems: 'center',
        borderWidth: 1,
        borderColor: '#e2e8f0',
    },
    closeButtonText: {
        fontSize: 20,
        color: '#0f172a',
        fontWeight: '800',
    },
    menuContainer: {
        flex: 1,
        padding: 16,
        backgroundColor: '#ffffff',
    },
    menuSection: {
        marginBottom: 12,
    },
    sectionHeader: {
        flexDirection: 'row',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: 14,
        backgroundColor: '#f8fafc',
        borderRadius: 14,
        marginBottom: 6,
        borderWidth: 1,
        borderColor: '#eef2f7',
    },
    sectionHeaderContent: {
        flexDirection: 'row',
        alignItems: 'center',
    },
    sectionIcon: {
        fontSize: 20,
        marginRight: 12,
    },
    sectionTitle: {
        fontSize: 13,
        fontWeight: '700',
        color: '#0f172a',
        letterSpacing: 0.6,
    },
    chevron: {
        fontSize: 12,
        color: '#64748b',
        fontWeight: '600',
    },
    sectionItems: {
        marginLeft: 8,
        marginTop: 4,
    },
    menuItem: {
        flexDirection: 'row',
        alignItems: 'center',
        padding: 14,
        paddingLeft: 20,
        borderRadius: 14,
        marginBottom: 4,
        backgroundColor: '#ffffff',
        borderWidth: 1,
        borderColor: '#f1f5f9',
    },
    menuItemIcon: {
        fontSize: 20,
        marginRight: 14,
    },
    menuItemLabel: {
        fontSize: 15,
        color: '#334155',
        fontWeight: '500',
    },
    menuItemChevron: {
        marginLeft: 'auto',
        fontSize: 18,
        color: '#94a3b8',
        fontWeight: '600',
    },
    footer: {
        padding: 20,
        borderTopWidth: 1,
        borderTopColor: '#e2e8f0',
        backgroundColor: '#ffffff',
    },
    languageSelector: {
        flexDirection: 'row',
        alignItems: 'center',
        padding: 14,
        backgroundColor: '#f0f9ff',
        borderRadius: 12,
        marginBottom: 12,
        borderWidth: 1,
        borderColor: '#bfdbfe',
    },
    languageSelectorIcon: {
        fontSize: 18,
        marginRight: 12,
    },
    languageSelectorContent: {
        flex: 1,
    },
    languageSelectorLabel: {
        fontSize: 12,
        color: '#64748b',
        fontWeight: '600',
        textTransform: 'uppercase',
        letterSpacing: 0.5,
    },
    languageSelectorValue: {
        fontSize: 13,
        color: '#0066cc',
        fontWeight: '700',
        marginTop: 2,
    },
    languageMenuAbove: {
        backgroundColor: '#ffffff',
        borderRadius: 10,
        marginBottom: 12,
        overflow: 'hidden',
        borderWidth: 1,
        borderColor: '#e2e8f0',
    },
    languageMenuItem: {
        paddingHorizontal: 16,
        paddingVertical: 12,
        borderBottomWidth: 1,
        borderBottomColor: '#f1f5f9',
    },
    languageMenuItemActive: {
        backgroundColor: '#e3f2fd',
    },
    languageMenuItemText: {
        fontSize: 13,
        color: '#475569',
        fontWeight: '500',
    },
    languageMenuItemTextActive: {
        color: '#0066cc',
        fontWeight: '700',
    },
    logoutButton: {
        flexDirection: 'row',
        alignItems: 'center',
        justifyContent: 'center',
        padding: 12,
        backgroundColor: '#ffffff',
        borderRadius: 12,
        borderWidth: 1,
        borderColor: '#fee2e2',
    },
    logoutText: {
        fontSize: 14,
        fontWeight: '700',
        color: '#dc2626',
    },
});

export default Sidebar;
