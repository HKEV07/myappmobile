import React, { useState } from 'react';
import {
    View,
    Text,
    StyleSheet,
    TextInput,
    TouchableOpacity,
    ScrollView,
    Alert,
    ActivityIndicator,
} from 'react-native';
import { useAuth } from '../contexts/AuthContext';

interface RegisterScreenProps {
    navigation: any;
}

const RegisterScreen: React.FC<RegisterScreenProps> = ({ navigation }) => {
    const { register } = useAuth();
    const [currentStep, setCurrentStep] = useState(1);
    const [loading, setLoading] = useState(false);
    const [showPassword, setShowPassword] = useState(false);
    const [showConfirmPassword, setShowConfirmPassword] = useState(false);
    const [errors, setErrors] = useState<{ [key: string]: string }>({});
    const [emailVerified, setEmailVerified] = useState(false);
    const [verificationCode, setVerificationCode] = useState('');
    const [verificationCodeInput, setVerificationCodeInput] = useState('');

    // Step 1: Personal Info
    const [firstName, setFirstName] = useState('');
    const [lastName, setLastName] = useState('');
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    const [confirmPassword, setConfirmPassword] = useState('');
    const [phone, setPhone] = useState('');
    const [city, setCity] = useState('');

    // Step 2: Company Info
    const [companyName, setCompanyName] = useState('');
    const [legalForm, setLegalForm] = useState('');
    const [country, setCountry] = useState('');
    const [address, setAddress] = useState('');
    const [formula, setFormula] = useState('');

    const validateStep1 = () => {
        const newErrors: { [key: string]: string } = {};

        if (!firstName.trim()) newErrors.firstName = 'First name is required';
        if (!lastName.trim()) newErrors.lastName = 'Last name is required';

        if (!email.trim()) {
            newErrors.email = 'Email is required';
        } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
            newErrors.email = 'Invalid email format';
        }

        if (!phone.trim()) newErrors.phone = 'Phone number is required';
        if (!city.trim()) newErrors.city = 'City is required';

        if (!password) {
            newErrors.password = 'Password is required';
        } else if (password.length < 8) {
            newErrors.password = 'Password must be at least 8 characters';
        }

        if (password !== confirmPassword) {
            newErrors.confirmPassword = 'Passwords do not match';
        }

        setErrors(newErrors);
        return Object.keys(newErrors).length === 0;
    };

    const handleSendVerificationCode = async () => {
        setLoading(true);
        try {
            // Generate a random 6-digit code for demo
            const code = Math.floor(100000 + Math.random() * 900000).toString();
            setVerificationCode(code);
            Alert.alert('Code Sent', `Verification code sent to ${email}\n\nDemo Code: ${code}`);
        } catch (error: any) {
            Alert.alert('Error', 'Failed to send verification code');
        } finally {
            setLoading(false);
        }
    };

    const handleVerifyCode = () => {
        if (verificationCodeInput.trim() === '') {
            setErrors({ verificationCode: 'Verification code is required' });
            return;
        }
        if (verificationCodeInput !== verificationCode) {
            setErrors({ verificationCode: 'Invalid verification code' });
            return;
        }
        setEmailVerified(true);
        setErrors({});
        Alert.alert('Success', 'Email verified! Proceed to next step.');
    };

    const validateStep2 = () => {
        const newErrors: { [key: string]: string } = {};

        if (!companyName.trim()) newErrors.companyName = 'Company name is required';
        if (!legalForm) newErrors.legalForm = 'Legal form is required';
        if (!country) newErrors.country = 'Country is required';
        if (!address.trim()) newErrors.address = 'Address is required';
        if (!formula) newErrors.formula = 'Formula is required';

        setErrors(newErrors);
        return Object.keys(newErrors).length === 0;
    };

    const handleNext = async () => {
        if (currentStep === 1) {
            if (validateStep1()) {
                setErrors({});
                // Don't move to next step until email is verified
            }
        } else if (currentStep === 2) {
            if (validateStep2()) {
                await handleRegister();
            }
        }
    };

    const handleRegister = async () => {
        setLoading(true);
        try {
            await register({
                first_name: firstName,
                last_name: lastName,
                email,
                password,
                phone,
                city,
                company_name: companyName,
                legal_form: legalForm,
                country,
                address,
                formula,
            });

            Alert.alert('Success', 'Registration completed successfully!');
        } catch (error: any) {
            Alert.alert('Registration Failed', error.message || 'An error occurred');
        } finally {
            setLoading(false);
        }
    };

    return (
        <ScrollView style={styles.container}>
            <View style={styles.content}>
                <Text style={styles.title}>Créer un compte</Text>
                
                {/* Step Indicators */}
                <View style={styles.stepIndicatorContainer}>
                    <View style={styles.stepIndicators}>
                        <View style={[styles.stepCircle, currentStep >= 1 && styles.stepCircleActive]}>
                            <Text style={[styles.stepNumber, currentStep >= 1 && styles.stepNumberActive]}>1</Text>
                        </View>
                        <View style={[styles.stepLine, currentStep >= 2 && styles.stepLineActive]} />
                        <View style={[styles.stepCircle, currentStep >= 2 && styles.stepCircleActive]}>
                            <Text style={[styles.stepNumber, currentStep >= 2 && styles.stepNumberActive]}>2</Text>
                        </View>
                    </View>
                    <View style={styles.stepLabels}>
                        <Text style={[styles.stepLabel, currentStep === 1 && styles.stepLabelActive]}>
                            Détails personnels
                        </Text>
                        <Text style={[styles.stepLabel, currentStep === 2 && styles.stepLabelActive]}>
                            Entreprise
                        </Text>
                    </View>
                </View>

                <View style={styles.formContainer}>
                    {currentStep === 1 ? (
                        <>
                            {/* First Name */}
                            <View style={styles.inputGroup}>
                                <TextInput
                                    style={[styles.input, errors.firstName && styles.inputError]}
                                    placeholder="Prénom"
                                    value={firstName}
                                    onChangeText={setFirstName}
                                    editable={!loading}
                                    placeholderTextColor="#999"
                                />
                                {errors.firstName && <Text style={styles.errorText}>{errors.firstName}</Text>}
                            </View>

                            {/* Last Name */}
                            <View style={styles.inputGroup}>
                                <TextInput
                                    style={[styles.input, errors.lastName && styles.inputError]}
                                    placeholder="Nom"
                                    value={lastName}
                                    onChangeText={setLastName}
                                    editable={!loading}
                                    placeholderTextColor="#999"
                                />
                                {errors.lastName && <Text style={styles.errorText}>{errors.lastName}</Text>}
                            </View>

                            {/* Email */}
                            <View style={styles.inputGroup}>
                                <TextInput
                                    style={[styles.input, emailVerified && styles.inputVerified, errors.email && styles.inputError]}
                                    placeholder="Email"
                                    value={email}
                                    onChangeText={setEmail}
                                    keyboardType="email-address"
                                    autoCapitalize="none"
                                    editable={!loading && !emailVerified}
                                    placeholderTextColor="#999"
                                />
                                {errors.email && <Text style={styles.errorText}>{errors.email}</Text>}
                            </View>

                            {/* Phone */}
                            <View style={styles.inputGroup}>
                                <TextInput
                                    style={[styles.input, errors.phone && styles.inputError]}
                                    placeholder="Téléphone"
                                    value={phone}
                                    onChangeText={setPhone}
                                    keyboardType="phone-pad"
                                    editable={!loading}
                                    placeholderTextColor="#999"
                                />
                                {errors.phone && <Text style={styles.errorText}>{errors.phone}</Text>}
                            </View>

                            {/* City */}
                            <View style={styles.inputGroup}>
                                <TextInput
                                    style={[styles.input, errors.city && styles.inputError]}
                                    placeholder="Ville"
                                    value={city}
                                    onChangeText={setCity}
                                    editable={!loading}
                                    placeholderTextColor="#999"
                                />
                                {errors.city && <Text style={styles.errorText}>{errors.city}</Text>}
                            </View>

                            {/* Password */}
                            <View style={styles.inputGroup}>
                                <View style={[styles.passwordContainer, errors.password && styles.inputError]}>
                                    <TextInput
                                        style={styles.passwordInput}
                                        placeholder="••••••••••••"
                                        value={password}
                                        onChangeText={setPassword}
                                        secureTextEntry={!showPassword}
                                        editable={!loading}
                                        placeholderTextColor="#999"
                                    />
                                </View>
                                {errors.password && <Text style={styles.errorText}>{errors.password}</Text>}
                            </View>

                            {/* Confirm Password */}
                            <View style={styles.inputGroup}>
                                <View style={[styles.passwordContainer, errors.confirmPassword && styles.inputError]}>
                                    <TextInput
                                        style={styles.passwordInput}
                                        placeholder="Confirmer le mot de passe"
                                        value={confirmPassword}
                                        onChangeText={setConfirmPassword}
                                        secureTextEntry={!showConfirmPassword}
                                        editable={!loading}
                                        placeholderTextColor="#999"
                                    />
                                </View>
                                {errors.confirmPassword && <Text style={styles.errorText}>{errors.confirmPassword}</Text>}
                            </View>

                            {/* Email Verification Button */}
                            {!emailVerified && (
                                <TouchableOpacity
                                    style={[styles.button, styles.primaryButton, loading && styles.buttonDisabled]}
                                    onPress={handleSendVerificationCode}
                                    disabled={loading}
                                >
                                    {loading ? (
                                        <ActivityIndicator color="#ffffff" />
                                    ) : (
                                        <Text style={styles.primaryButtonText}>Vérification d'email</Text>
                                    )}
                                </TouchableOpacity>
                            )}

                            {/* Verification Code Section */}
                            {verificationCode && !emailVerified && (
                                <>
                                    <View style={styles.inputGroup}>
                                        <TextInput
                                            style={[styles.input, errors.verificationCode && styles.inputError]}
                                            placeholder="Code reçu par email"
                                            value={verificationCodeInput}
                                            onChangeText={setVerificationCodeInput}
                                            editable={!loading}
                                            placeholderTextColor="#999"
                                        />
                                        {errors.verificationCode && <Text style={styles.errorText}>{errors.verificationCode}</Text>}
                                    </View>

                                    <TouchableOpacity
                                        style={[styles.button, styles.primaryButton, loading && styles.buttonDisabled]}
                                        onPress={handleVerifyCode}
                                        disabled={loading}
                                    >
                                        {loading ? (
                                            <ActivityIndicator color="#ffffff" />
                                        ) : (
                                            <Text style={styles.primaryButtonText}>Vérifier le code</Text>
                                        )}
                                    </TouchableOpacity>
                                </>
                            )}

                            {/* Next Button */}
                            {emailVerified && (
                                <TouchableOpacity
                                    style={[styles.button, styles.primaryButton, loading && styles.buttonDisabled]}
                                    onPress={() => {
                                        setCurrentStep(2);
                                        setErrors({});
                                    }}
                                    disabled={loading}
                                >
                                    <Text style={styles.primaryButtonText}>Suivant</Text>
                                </TouchableOpacity>
                            )}
                        </>
                    ) : (
                        <>
                            {/* Company Name */}
                            <View style={styles.inputGroup}>
                                <TextInput
                                    style={[styles.input, errors.companyName && styles.inputError]}
                                    placeholder="Nom de l'entreprise"
                                    value={companyName}
                                    onChangeText={setCompanyName}
                                    editable={!loading}
                                    placeholderTextColor="#999"
                                />
                                {errors.companyName && <Text style={styles.errorText}>{errors.companyName}</Text>}
                            </View>

                            {/* Legal Form */}
                            <View style={styles.inputGroup}>
                                <TextInput
                                    style={[styles.input, errors.legalForm && styles.inputError]}
                                    placeholder="Forme juridique"
                                    value={legalForm}
                                    onChangeText={setLegalForm}
                                    editable={!loading}
                                    placeholderTextColor="#999"
                                />
                                {errors.legalForm && <Text style={styles.errorText}>{errors.legalForm}</Text>}
                            </View>

                            {/* Country */}
                            <View style={styles.inputGroup}>
                                <TextInput
                                    style={[styles.input, errors.country && styles.inputError]}
                                    placeholder="Pays"
                                    value={country}
                                    onChangeText={setCountry}
                                    editable={!loading}
                                    placeholderTextColor="#999"
                                />
                                {errors.country && <Text style={styles.errorText}>{errors.country}</Text>}
                            </View>

                            {/* Address */}
                            <View style={styles.inputGroup}>
                                <TextInput
                                    style={[styles.input, errors.address && styles.inputError]}
                                    placeholder="Adresse"
                                    value={address}
                                    onChangeText={setAddress}
                                    editable={!loading}
                                    placeholderTextColor="#999"
                                />
                                {errors.address && <Text style={styles.errorText}>{errors.address}</Text>}
                            </View>

                            {/* Formula */}
                            <View style={styles.inputGroup}>
                                <Text style={styles.formulaLabel}>Forfait</Text>
                                <View style={styles.formulaContainer}>
                                    {['Cabinet', 'Essential', 'Pro'].map((f) => (
                                        <TouchableOpacity
                                            key={f}
                                            style={[
                                                styles.formulaOption,
                                                formula === f.toLowerCase() && styles.formulaOptionSelected,
                                            ]}
                                            onPress={() => setFormula(f.toLowerCase())}
                                            disabled={loading}
                                        >
                                            <Text
                                                style={[
                                                    styles.formulaText,
                                                    formula === f.toLowerCase() && styles.formulaTextSelected,
                                                ]}
                                            >
                                                {f}
                                            </Text>
                                        </TouchableOpacity>
                                    ))}
                                </View>
                                {errors.formula && <Text style={styles.errorText}>{errors.formula}</Text>}
                            </View>

                            {/* Navigation Buttons */}
                            <View style={styles.buttonContainer}>
                                <TouchableOpacity
                                    style={[styles.button, styles.secondaryButton]}
                                    onPress={() => {
                                        setCurrentStep(1);
                                        setErrors({});
                                    }}
                                    disabled={loading}
                                >
                                    <Text style={styles.secondaryButtonText}>Retour</Text>
                                </TouchableOpacity>
                                <TouchableOpacity
                                    style={[styles.button, styles.primaryButton, loading && styles.buttonDisabled]}
                                    onPress={handleNext}
                                    disabled={loading}
                                >
                                    {loading ? (
                                        <ActivityIndicator color="#ffffff" />
                                    ) : (
                                        <Text style={styles.primaryButtonText}>Créer un compte</Text>
                                    )}
                                </TouchableOpacity>
                            </View>
                        </>
                    )}

                    {/* Login Link */}
                    <TouchableOpacity onPress={() => navigation.navigate('Login')} disabled={loading}>
                        <Text style={styles.loginLink}>
                            Vous avez déjà un compte? <Text style={styles.loginLinkBold}>Connectez-vous</Text>
                        </Text>
                    </TouchableOpacity>
                </View>
            </View>
        </ScrollView>
    );
};

const styles = StyleSheet.create({
    container: {
        flex: 1,
        backgroundColor: '#f5f7fa',
    },
    content: {
        padding: 20,
        paddingBottom: 40,
    },
    title: {
        fontSize: 24,
        fontWeight: '600',
        color: '#1a1a1a',
        marginBottom: 24,
        textAlign: 'center',
    },
    stepIndicatorContainer: {
        marginBottom: 24,
    },
    stepIndicators: {
        flexDirection: 'row',
        alignItems: 'center',
        justifyContent: 'center',
        marginBottom: 12,
    },
    stepCircle: {
        width: 40,
        height: 40,
        borderRadius: 20,
        backgroundColor: '#e0e0e0',
        alignItems: 'center',
        justifyContent: 'center',
    },
    stepCircleActive: {
        backgroundColor: '#0066cc',
    },
    stepNumber: {
        fontSize: 16,
        fontWeight: '600',
        color: '#999',
    },
    stepNumberActive: {
        color: '#ffffff',
    },
    stepLine: {
        width: 40,
        height: 2,
        backgroundColor: '#e0e0e0',
        marginHorizontal: 8,
    },
    stepLineActive: {
        backgroundColor: '#0066cc',
    },
    stepLabels: {
        flexDirection: 'row',
        justifyContent: 'space-between',
        paddingHorizontal: 20,
    },
    stepLabel: {
        fontSize: 12,
        color: '#999',
        flex: 1,
        textAlign: 'center',
    },
    stepLabelActive: {
        color: '#0066cc',
        fontWeight: '600',
    },
    formContainer: {
        backgroundColor: '#ffffff',
        borderRadius: 12,
        padding: 20,
        shadowColor: '#000',
        shadowOffset: { width: 0, height: 2 },
        shadowOpacity: 0.08,
        shadowRadius: 8,
        elevation: 3,
    },
    inputGroup: {
        marginBottom: 16,
    },
    label: {
        fontSize: 14,
        fontWeight: '600',
        color: '#333',
        marginBottom: 8,
    },
    formulaLabel: {
        fontSize: 14,
        fontWeight: '600',
        color: '#333',
        marginBottom: 8,
    },
    input: {
        borderWidth: 1,
        borderColor: '#e0e0e0',
        borderRadius: 8,
        padding: 12,
        fontSize: 14,
        color: '#333',
        backgroundColor: '#f9f9f9',
    },
    inputVerified: {
        backgroundColor: '#e6f0ff',
        borderColor: '#0066cc',
    },
    inputError: {
        borderColor: '#ff4444',
        backgroundColor: '#fff5f5',
    },
    errorText: {
        color: '#ff4444',
        fontSize: 12,
        marginTop: 4,
    },
    passwordContainer: {
        flexDirection: 'row',
        alignItems: 'center',
        borderWidth: 1,
        borderColor: '#e0e0e0',
        borderRadius: 8,
        paddingRight: 10,
        backgroundColor: '#f9f9f9',
    },
    passwordInput: {
        flex: 1,
        padding: 12,
        fontSize: 14,
        color: '#333',
    },
    showPasswordText: {
        fontSize: 12,
        color: '#0066cc',
        fontWeight: '600',
    },
    formulaContainer: {
        flexDirection: 'row',
        justifyContent: 'space-between',
        gap: 8,
    },
    formulaOption: {
        flex: 1,
        borderWidth: 1,
        borderColor: '#e0e0e0',
        borderRadius: 8,
        padding: 12,
        alignItems: 'center',
        backgroundColor: '#f9f9f9',
    },
    formulaOptionSelected: {
        borderColor: '#0066cc',
        backgroundColor: '#e6f0ff',
    },
    formulaText: {
        color: '#666',
        fontSize: 14,
        fontWeight: '500',
    },
    formulaTextSelected: {
        color: '#0066cc',
        fontWeight: '600',
    },
    buttonContainer: {
        flexDirection: 'row',
        gap: 12,
        marginTop: 20,
    },
    button: {
        flex: 1,
        borderRadius: 8,
        padding: 14,
        alignItems: 'center',
        justifyContent: 'center',
        minHeight: 44,
    },
    primaryButton: {
        backgroundColor: '#0066cc',
    },
    secondaryButton: {
        backgroundColor: '#f0f0f0',
        borderWidth: 1,
        borderColor: '#e0e0e0',
    },
    buttonDisabled: {
        opacity: 0.6,
    },
    primaryButtonText: {
        color: '#ffffff',
        fontSize: 15,
        fontWeight: '600',
    },
    secondaryButtonText: {
        color: '#333',
        fontSize: 15,
        fontWeight: '600',
    },
    loginLink: {
        textAlign: 'center',
        color: '#666',
        fontSize: 14,
        marginTop: 16,
    },
    loginLinkBold: {
        color: '#0066cc',
        fontWeight: '600',
    },
});

export default RegisterScreen;
