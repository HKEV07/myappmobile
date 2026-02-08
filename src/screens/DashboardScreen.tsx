import React, { useState } from 'react';
import {
    View,
    Text,
    StyleSheet,
    TouchableOpacity,
    ScrollView,
    SafeAreaView,
    RefreshControl,
    StatusBar,
} from 'react-native';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../contexts/AuthContext';
import Sidebar from '../components/Sidebar';
import FluxTresorerie from '../components/FluxTresorerie';
import BlocVentes from '../components/BlocVentes';
import BlocAchats from '../components/BlocAchats';

interface DashboardScreenProps {
    navigation: any;
}

const DashboardScreen: React.FC<DashboardScreenProps> = ({ navigation }) => {
    const { state } = useAuth();
    const { t } = useTranslation();
    const [sidebarVisible, setSidebarVisible] = useState(false);
    const [refreshing, setRefreshing] = useState(false);

    const onRefresh = async () => {
        setRefreshing(true);
        // Components will auto-refresh via their useEffect
        setTimeout(() => setRefreshing(false), 1000);
    };

    const getGreeting = () => {
        const hour = new Date().getHours();
        if (hour < 12) return 'Bonjour';
        if (hour < 18) return 'Bon après-midi';
        return 'Bonsoir';
    };

    return (
        <View style={styles.fullScreenContainer}>
            <StatusBar
                barStyle="dark-content"
                backgroundColor="#ffffff"
                translucent={false}
            />
            <SafeAreaView style={styles.safeArea}>
                <View style={styles.container}>
                    {/* Header */}
                    <View style={styles.header}>
                        <TouchableOpacity
                            style={styles.menuButton}
                            onPress={() => setSidebarVisible(true)}
                        >
                            <Text style={styles.menuIcon}>☰</Text>
                        </TouchableOpacity>
                        <View style={styles.headerContent}>
                            <Text style={styles.greeting}>
                                {t('dashboard.welcome')}, {state.userData?.last_name}!
                            </Text>
                            <Text style={styles.headerSubtitle}>{t('dashboard.title')}</Text>
                        </View>
                        <View style={styles.headerRight}>
                            <Text style={styles.notificationIcon}>🔔</Text>
                        </View>
                    </View>

                    {/* Dashboard Content */}
                    <ScrollView
                        style={styles.content}
                        showsVerticalScrollIndicator={false}
                        refreshControl={
                            <RefreshControl refreshing={refreshing} onRefresh={onRefresh} />
                        }
                    >
                        {/* Dashboard Blocks */}
                        <FluxTresorerie />
                        <BlocVentes />
                        <BlocAchats />

                        {/* Footer Spacing */}
                        <View style={styles.footer} />
                    </ScrollView>

                    {/* Sidebar */}
                    <Sidebar
                        visible={sidebarVisible}
                        onClose={() => setSidebarVisible(false)}
                        navigation={navigation}
                    />
                </View>
            </SafeAreaView>
        </View>
    );
};

const styles = StyleSheet.create({
    fullScreenContainer: {
        flex: 1,
        backgroundColor: '#f1f5f9',
    },
    safeArea: {
        flex: 1,
        backgroundColor: '#f1f5f9',
    },
    container: {
        flex: 1,
        backgroundColor: '#f1f5f9',
    },
    header: {
        flexDirection: 'row',
        alignItems: 'center',
        justifyContent: 'space-between',
        paddingHorizontal: 16,
        paddingVertical: 12,
        paddingTop: 8,
        backgroundColor: '#ffffff',
        borderBottomWidth: 0,
        shadowColor: '#000',
        shadowOffset: { width: 0, height: 2 },
        shadowOpacity: 0.08,
        shadowRadius: 4,
        elevation: 2,
    },
    menuButton: {
        width: 44,
        height: 44,
        borderRadius: 22,
        backgroundColor: '#ffffff',
        justifyContent: 'center',
        alignItems: 'center',
        shadowColor: '#3b82f6',
        shadowOffset: { width: 0, height: 1 },
        shadowOpacity: 0.15,
        shadowRadius: 3,
        elevation: 2,
        borderWidth: 1.5,
        borderColor: '#e0e7ff',
    },
    menuIcon: {
        fontSize: 22,
        color: '#3b82f6',
        fontWeight: '600',
    },
    headerContent: {
        flex: 1,
        marginLeft: 12,
    },
    greeting: {
        fontSize: 18,
        fontWeight: '800',
        color: '#0f172a',
        marginBottom: 2,
        letterSpacing: 0.3,
    },
    headerSubtitle: {
        fontSize: 12,
        color: '#64748b',
        fontWeight: '500',
    },
    headerRight: {
        width: 44,
        height: 44,
        borderRadius: 22,
        backgroundColor: '#fef3c7',
        justifyContent: 'center',
        alignItems: 'center',
        borderWidth: 2,
        borderColor: '#fde047',
    },
    notificationIcon: {
        fontSize: 20,
    },
    content: {
        flex: 1,
        padding: 12,
        paddingTop: 12,
    },

    welcomeCard: {
        backgroundColor: '#ffffff',
        borderRadius: 20,
        padding: 24,
        marginBottom: 20,
        flexDirection: 'row',
        justifyContent: 'space-between',
        alignItems: 'center',
        shadowColor: '#3b82f6',
        shadowOffset: { width: 0, height: 6 },
        shadowOpacity: 0.15,
        shadowRadius: 12,
        elevation: 6,
        borderLeftWidth: 4,
        borderLeftColor: '#3b82f6',
    },
    welcomeContent: {
        flex: 1,
    },
    welcomeTitle: {
        fontSize: 24,
        fontWeight: '900',
        color: '#0f172a',
        marginBottom: 6,
        letterSpacing: 0.5,
    },
    welcomeSubtitle: {
        fontSize: 15,
        color: '#64748b',
        fontWeight: '500',
        lineHeight: 22,
    },
    welcomeIcon: {
        fontSize: 52,
    },

    footer: {
        height: 40,
    },
});

export default DashboardScreen;
