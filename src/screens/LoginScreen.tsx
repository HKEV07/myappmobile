import React, { useState, useEffect } from 'react';
import {
    View,
    Text,
    StyleSheet,
    TextInput,
    TouchableOpacity,
    ScrollView,
    Alert,
    ActivityIndicator,
    Image,
} from 'react-native';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../contexts/AuthContext';
import { useLanguage } from '../contexts/LanguageContext';

interface LoginScreenProps {
    navigation: any;
}

const LoginScreen: React.FC<LoginScreenProps> = ({ navigation }) => {
    const { login } = useAuth();
    const { t } = useTranslation();
    const { currentLanguage, changeLanguage, supportedLanguages } = useLanguage();
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    const [loading, setLoading] = useState(false);
    const [showPassword, setShowPassword] = useState(false);
    const [rememberMe, setRememberMe] = useState(false);
    const [errors, setErrors] = useState<{ [key: string]: string }>({});
    const [logoutMessage, setLogoutMessage] = useState<string | null>(null);
    const [showLanguageMenu, setShowLanguageMenu] = useState(false);

    useEffect(() => {
        loadSavedEmail();
    }, []);

    const loadSavedEmail = async () => {
        try {
            const savedEmail = await import('@react-native-async-storage/async-storage').then(
                async (storage) => {
                    const email = await storage.default.getItem('saved_email');
                    return email;
                }
            );
            if (savedEmail) {
                setEmail(savedEmail);
                setRememberMe(true);
            }
        } catch (error) {
            console.error('Error loading saved email:', error);
        }
    };

    const validateForm = () => {
        const newErrors: { [key: string]: string } = {};

        if (!email) {
            t('login.emailRequired');
        } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
            newErrors.email = t('login.emailInvalid');
        }

        if (!password) {
            newErrors.password = t('login.passwordRequired')
            newErrors.password = 'Password is required';
        }

        setErrors(newErrors);
        return Object.keys(newErrors).length === 0;
    };

    const handleLogin = async () => {
        if (!validateForm()) return;

        setLoading(true);
        try {
            await login(email, password, rememberMe);
            setErrors({});
        } catch (error: any) {
            Alert.alert(t('login.loginFailed'), error.message || t('common.error'));
        } finally {
            setLoading(false);
        }
    };

    const handleChangeLanguage = async (lang: string) => {
        await changeLanguage(lang);
        setShowLanguageMenu(false);
    };

    return (
        <View style={styles.screenContainer}>
            {/* Language Switcher - Fixed Header Outside ScrollView */}
            <View style={styles.headerTop}>
                <View />

            </View>

            <ScrollView style={styles.container} showsVerticalScrollIndicator={false}>
                {/* Hero Section */}
                <View style={styles.heroSection}>
                    <View style={styles.languageSwitcherContainer}>
                        <TouchableOpacity
                            style={styles.languageButtonPro}
                            onPress={() => setShowLanguageMenu(!showLanguageMenu)}
                            activeOpacity={0.7}
                        >
                            <Text style={styles.languageButtonIconPro}>🌐</Text>
                            <Text style={styles.languageButtonTextPro}>
                                {supportedLanguages.find(lang => lang.code === currentLanguage)?.code.toUpperCase()}
                            </Text>
                            <Text style={styles.languageChevron}>▼</Text>
                        </TouchableOpacity>

                        {showLanguageMenu && (
                            <View style={styles.languageMenuPro}>
                                {supportedLanguages.map((lang) => (
                                    <TouchableOpacity
                                        key={lang.code}
                                        style={[
                                            styles.languageOptionPro,
                                            currentLanguage === lang.code && styles.languageOptionActivePro
                                        ]}
                                        onPress={() => handleChangeLanguage(lang.code)}
                                        activeOpacity={0.6}
                                    >
                                        <Text style={[
                                            styles.languageOptionTextPro,
                                            currentLanguage === lang.code && styles.languageOptionTextActivePro
                                        ]}>
                                            {lang.code === 'en' ? '🇬🇧' : '🇫🇷'} {lang.name}
                                        </Text>
                                        {currentLanguage === lang.code && (
                                            <Text style={styles.checkmarkPro}>✓</Text>
                                        )}
                                    </TouchableOpacity>
                                ))}
                            </View>
                        )}
                    </View>
                    <Image
                        source={require('../../public/CLARIStt.png')}
                        style={styles.logo}
                        resizeMode="contain"
                    />

                </View>

                <View style={styles.content}>
                    {/* Welcome Message */}
                    {/* <View style={styles.headerSection}>
                    <Text style={styles.title}>{t('login.title')}</Text>
                    <Text style={styles.subtitle}>{t('login.subtitle')}</Text>
                </View> */}

                    {/* Message Box */}
                    {logoutMessage && (
                        <View style={styles.messageBox}>
                            <Text style={styles.messageText}>{logoutMessage}</Text>
                        </View>
                    )}

                    <View style={styles.formContainer}>
                        {/* Email Input */}
                        <View style={styles.inputGroup}>
                            <Text style={styles.label}>{t('common.email')}</Text>
                            <TextInput
                                style={[styles.input, errors.email && styles.inputError]}
                                placeholder="your@email.com"
                                value={email}
                                onChangeText={setEmail}
                                keyboardType="email-address"
                                autoCapitalize="none"
                                editable={!loading}
                            />
                            {errors.email && <Text style={styles.errorText}>{errors.email}</Text>}
                        </View>

                        {/* Password Input */}
                        <View style={styles.inputGroup}>
                            <Text style={styles.label}>{t('common.password')}</Text>
                            <View style={[styles.passwordContainer, errors.password && styles.inputError]}>
                                <TextInput
                                    style={styles.passwordInput}
                                    placeholder="••••••••••••"
                                    value={password}
                                    onChangeText={setPassword}
                                    secureTextEntry={!showPassword}
                                    editable={!loading}
                                />
                                <TouchableOpacity
                                    onPress={() => setShowPassword(!showPassword)}
                                    disabled={loading}
                                >
                                    <Text style={styles.showPasswordText}>
                                        {showPassword ? 'Hide' : 'Show'}
                                    </Text>
                                </TouchableOpacity>
                            </View>
                            {errors.password && <Text style={styles.errorText}>{errors.password}</Text>}
                        </View>

                        {/* Remember Me */}
                        <View style={styles.rememberContainer}>
                            <TouchableOpacity
                                style={styles.checkbox}
                                onPress={() => setRememberMe(!rememberMe)}
                            >
                                <View style={[styles.checkboxBox, rememberMe && styles.checkboxBoxChecked]}>
                                    {rememberMe && <Text style={styles.checkmark}>✓</Text>}
                                </View>
                            </TouchableOpacity>
                            <Text style={styles.rememberText}>{t('login.rememberMe')}</Text>
                        </View>

                        {/* Login Button */}
                        <TouchableOpacity
                            style={[styles.loginButton, loading && styles.buttonDisabled]}
                            onPress={handleLogin}
                            disabled={loading}
                        >
                            {loading ? (
                                <ActivityIndicator color="#ffffff" />
                            ) : (
                                <Text style={styles.loginButtonText}>{t('login.signIn')}</Text>
                            )}
                        </TouchableOpacity>

                        {/* Register Link */}
                        <TouchableOpacity
                            onPress={() => navigation.navigate('Register')}
                            disabled={loading}
                        >
                            <Text style={styles.registerLink}>
                                {t('login.noAccount')} <Text style={styles.registerLinkBold}>{t('login.signUp')}</Text>
                            </Text>
                        </TouchableOpacity>

                        {/* Forgot Password Link */}
                        <TouchableOpacity
                            onPress={() => navigation.navigate('ResetPassword')}
                            disabled={loading}
                        >
                            <Text style={styles.forgotPassword}>{t('login.forgotPassword')}</Text>
                        </TouchableOpacity>
                    </View>
                </View>
            </ScrollView>
        </View>
    );
};

const styles = StyleSheet.create({
    screenContainer: {
        flex: 1,
        backgroundColor: '#f0f2f7',
    },
    container: {
        flex: 1,
        backgroundColor: '#f0f2f7',
    },
    headerTop: {
        flexDirection: 'row',
        justifyContent: 'space-between',
        alignItems: 'center',
        paddingHorizontal: 20,
        paddingTop: 12,
        paddingBottom: 12,
        backgroundColor: '#ffffff',
        borderBottomWidth: 1,
        borderBottomColor: '#e8eef5',
        zIndex: 100,
    },
    languageSwitcherContainer: {
        position: 'relative',
        zIndex: 1000,
    },
    languageButtonPro: {
        flexDirection: 'row',
        alignItems: 'center',
        paddingHorizontal: 12,
        paddingVertical: 8,
        backgroundColor: '#f8f9fa',
        borderRadius: 8,
        borderWidth: 1,
        borderColor: '#e8eef5',
        shadowColor: '#000',
        shadowOffset: { width: 0, height: 1 },
        shadowOpacity: 0.06,
        shadowRadius: 2,
        elevation: 1,
    },
    languageButtonIconPro: {
        fontSize: 16,
        marginRight: 6,
    },
    languageButtonTextPro: {
        fontSize: 12,
        fontWeight: '700',
        color: '#1a2a4a',
        letterSpacing: 0.5,
    },
    languageChevron: {
        fontSize: 10,
        color: '#64748b',
        marginLeft: 4,
        fontWeight: '600',
    },
    languageMenuPro: {
        position: 'absolute',
        top: '100%',
        right: 0,
        backgroundColor: '#ffffff',
        borderRadius: 10,
        minWidth: 180,
        marginTop: 8,
        shadowColor: '#000',
        shadowOffset: { width: 0, height: 6 },
        shadowOpacity: 0.15,
        shadowRadius: 16,
        elevation: 8,
        overflow: 'hidden',
        borderWidth: 1,
        borderColor: '#e8eef5',
        zIndex: 2000,
    },
    languageOptionPro: {
        flexDirection: 'row',
        alignItems: 'center',
        justifyContent: 'space-between',
        paddingHorizontal: 16,
        paddingVertical: 14,
        borderBottomWidth: 1,
        borderBottomColor: '#f0f2f7',
    },
    languageOptionActivePro: {
        backgroundColor: '#eff6ff',
    },
    languageOptionTextPro: {
        fontSize: 13,
        color: '#475569',
        fontWeight: '500',
    },
    languageOptionTextActivePro: {
        color: '#0066cc',
        fontWeight: '700',
    },
    checkmarkPro: {
        fontSize: 14,
        color: '#0066cc',
        fontWeight: '800',
    },
    heroSection: {
        // backgroundColor: '#0052a3',
        paddingTop: 50,
        paddingBottom: 50,
        paddingHorizontal: 20,
        alignItems: 'center',
        justifyContent: 'center',
    },
    logo: {
        width: 280,
        height: 170,
    },
    content: {
        paddingHorizontal: 20,
        paddingTop: 0,
        paddingBottom: 40,
    },
    headerSection: {
        marginBottom: 28,
    },
    title: {
        fontSize: 26,
        fontWeight: '800',
        color: '#1a1a1a',
        marginBottom: 8,
        textAlign: 'center',
    },
    subtitle: {
        fontSize: 14,
        color: '#666',
        lineHeight: 22,
    },
    messageBox: {
        backgroundColor: '#e8f5e9',
        borderRadius: 12,
        paddingHorizontal: 14,
        paddingVertical: 12,
        marginBottom: 24,
        borderLeftWidth: 4,
        borderLeftColor: '#4caf50',
    },
    messageText: {
        color: '#2e7d32',
        fontSize: 13,
        fontWeight: '500',
    },
    formContainer: {
        backgroundColor: '#ffffff',
        borderRadius: 16,
        paddingHorizontal: 20,
        paddingVertical: 24,
        shadowColor: '#000',
        shadowOffset: { width: 0, height: 2 },
        shadowOpacity: 0.08,
        shadowRadius: 8,
        elevation: 3,
        marginBottom: 20,
    },
    inputGroup: {
        marginBottom: 18,
    },
    label: {
        fontSize: 12,
        fontWeight: '700',
        color: '#1a1a1a',
        marginBottom: 8,
        textTransform: 'uppercase',
        letterSpacing: 0.5,
    },
    input: {
        borderWidth: 1,
        borderColor: '#e8e8e8',
        borderRadius: 10,
        paddingHorizontal: 14,
        paddingVertical: 12,
        fontSize: 15,
        color: '#333',
        backgroundColor: '#f8f9fa',
    },
    inputError: {
        borderColor: '#f44336',
        backgroundColor: '#ffebee',
    },
    errorText: {
        color: '#d32f2f',
        fontSize: 12,
        marginTop: 6,
        fontWeight: '500',
    },
    passwordContainer: {
        flexDirection: 'row',
        alignItems: 'center',
        borderWidth: 1,
        borderColor: '#e8e8e8',
        borderRadius: 10,
        paddingRight: 12,
        backgroundColor: '#f8f9fa',
    },
    passwordInput: {
        flex: 1,
        paddingHorizontal: 14,
        paddingVertical: 12,
        fontSize: 15,
        color: '#333',
    },
    showPasswordText: {
        fontSize: 11,
        color: '#0066cc',
        fontWeight: '700',
        paddingHorizontal: 4,
    },
    rememberContainer: {
        flexDirection: 'row',
        alignItems: 'center',
        marginBottom: 22,
        marginTop: 4,
    },
    checkbox: {
        marginRight: 10,
    },
    checkboxBox: {
        width: 20,
        height: 20,
        borderWidth: 2,
        borderColor: '#ddd',
        borderRadius: 5,
        justifyContent: 'center',
        alignItems: 'center',
        backgroundColor: '#fff',
    },
    checkboxBoxChecked: {
        backgroundColor: '#0066cc',
        borderColor: '#0066cc',
    },
    checkmark: {
        color: '#fff',
        fontSize: 12,
        fontWeight: '800',
    },
    rememberText: {
        fontSize: 13,
        color: '#555',
        fontWeight: '500',
    },
    loginButton: {
        backgroundColor: '#0066cc',
        borderRadius: 12,
        paddingVertical: 14,
        alignItems: 'center',
        marginBottom: 16,
        shadowColor: '#0066cc',
        shadowOffset: { width: 0, height: 3 },
        shadowOpacity: 0.25,
        shadowRadius: 6,
        elevation: 4,
    },
    buttonDisabled: {
        opacity: 0.6,
    },
    loginButtonText: {
        color: '#ffffff',
        fontSize: 15,
        fontWeight: '800',
        letterSpacing: 0.3,
    },
    registerLink: {
        textAlign: 'center',
        color: '#666',
        fontSize: 13,
        marginBottom: 12,
    },
    registerLinkBold: {
        color: '#0066cc',
        fontWeight: '800',
    },
    forgotPassword: {
        textAlign: 'center',
        color: '#0066cc',
        fontSize: 12,
        fontWeight: '700',
    },
});

export default LoginScreen;
