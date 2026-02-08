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
    Modal,
    // SvgXml,
} from 'react-native';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../contexts/AuthContext';
import { AuthService } from '../services/AuthService';
import { API_BASE_URL } from '../config';

interface RegisterScreenProps {
    navigation: any;
}

const RegisterScreen: React.FC<RegisterScreenProps> = ({ navigation }) => {
    const { register } = useAuth();
    const { t } = useTranslation();
    const authService = new AuthService(API_BASE_URL);

    // Steps: 1=Personal, 2=Email, 3=Company, 4=Formula, 5=Confirmation
    const [currentStep, setCurrentStep] = useState(1);
    const [loading, setLoading] = useState(false);
    const [emailVerified, setEmailVerified] = useState(false);
    const [companyNameAvailable, setCompanyNameAvailable] = useState<boolean | null>(null);
    const [errors, setErrors] = useState<{ [key: string]: string }>({});

    // Step 1: Personal Data
    const [firstName, setFirstName] = useState('');
    const [lastName, setLastName] = useState('');
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    const [confirmPassword, setConfirmPassword] = useState('');
    const [phone, setPhone] = useState('');
    const [acceptTerms, setAcceptTerms] = useState(false);
    const [showPassword, setShowPassword] = useState(false);
    const [showConfirmPassword, setShowConfirmPassword] = useState(false);

    // Step 2: Email Verification
    const [verificationCode, setVerificationCode] = useState('');

    // Step 3: Company Data
    const [companyName, setCompanyName] = useState('');
    const [legalForm, setLegalForm] = useState('');
    const [legalFormModalVisible, setLegalFormModalVisible] = useState(false);
    const [country, setCountry] = useState('');
    const [city, setCity] = useState('');
    const [address, setAddress] = useState('');
    const [creationDate, setCreationDate] = useState('');
    const [identificationNumber, setIdentificationNumber] = useState('');

    // Step 4: Formula
    const [formula, setFormula] = useState('');
    const [reductionCode, setReductionCode] = useState('');
    const [paymentDone, setPaymentDone] = useState(false);

    // Step 5: Final Confirmation
    const [acceptTermsFinal, setAcceptTermsFinal] = useState(false);
    const [acceptPrivacy, setAcceptPrivacy] = useState(false);

    // Email existence check
    const [emailExists, setEmailExists] = useState(false);

    // Legal form options
    const legalFormOptions = [
        { label: 'Sélectionner...', value: '' },
        { label: 'SARL', value: 'SARL' },
        { label: 'SA', value: 'SA' },
        { label: 'SAS', value: 'SAS' },
        { label: 'SNC', value: 'SNC' },
        { label: 'SCS', value: 'SCS' },
        { label: 'SCA', value: 'SCA' },
        { label: 'GIE', value: 'GIE' },
        { label: 'Auto-entrepreneur', value: 'Auto-entrepreneur' },
        { label: 'Association', value: 'Association' },
        { label: 'Autre', value: 'Autre' },
    ];

    // Plan options with pricing
    const planOptions = [
        {
            id: 'starter',
            icon: '📊',
            priceHT: 2400,
        },
        {
            id: 'professional',
            icon: '📈',
            priceHT: 4800,
        },
        {
            id: 'enterprise',
            icon: '👤',
            priceHT: 0,
            custom: true,
        },
    ];

    // Calculate pricing
    const calculatePricing = (planId: string, code: string = '') => {
        const plan = planOptions.find(p => p.id === planId);
        if (!plan || plan.custom) return { montantHT: 0, tva: 0, reduction: 0, montantTTC: 0 };

        let montantHT = plan.priceHT;
        let tva = Math.round(montantHT * 0.2);
        let reduction = 0;

        if (code === 'ACCES100') {
            reduction = montantHT + tva;
        } else if (code && montantHT > 0) {
            reduction = Math.round(montantHT * 0.1);
        }

        let montantTTC = montantHT + tva - reduction;
        return { montantHT, tva, reduction, montantTTC };
    };

    const validateStep1 = (): boolean => {
        const newErrors: { [key: string]: string } = {};

        if (!firstName.trim()) newErrors.firstName = t('register.firstNameRequired');
        if (!lastName.trim()) newErrors.lastName = t('register.lastNameRequired');
        if (!phone.trim()) newErrors.phone = t('register.phoneRequired');

        if (!email.trim()) {
            newErrors.email = t('register.emailRequired');
        } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
            newErrors.email = t('register.emailInvalid');
        } else if (emailExists) {
            newErrors.email = t('register.emailExists');
        }

        if (!password) {
            newErrors.password = t('register.passwordRequired');
        } else if (password.length < 8) {
            newErrors.password = t('register.passwordMinLength');
        }

        if (password !== confirmPassword) {
            newErrors.confirmPassword = t('register.passwordsNotMatch');
        }

        if (!acceptTerms) {
            newErrors.acceptTerms = t('register.acceptTerms');
        }

        setErrors(newErrors);
        return Object.keys(newErrors).length === 0;
    };

    const validateStep2 = (): boolean => {
        const newErrors: { [key: string]: string } = {};

        if (!verificationCode.trim()) {
            newErrors.verificationCode = t('register.verificationCodeRequired');
        } else if (verificationCode.length !== 6) {
            newErrors.verificationCode = t('register.verificationCodeLength');
        }

        setErrors(newErrors);
        return Object.keys(newErrors).length === 0;
    };

    const validateStep3 = (): boolean => {
        const newErrors: { [key: string]: string } = {};

        if (!companyName.trim()) newErrors.companyName = t('register.companyNameRequired');
        if (companyNameAvailable === false) newErrors.companyName = t('register.companyNameExists');
        if (!legalForm) newErrors.legalForm = t('register.legalFormRequired');
        if (!country) newErrors.country = t('register.countryRequired');
        if (!city.trim()) newErrors.city = t('register.cityRequired');
        if (!address.trim()) newErrors.address = t('register.addressRequired');

        setErrors(newErrors);
        return Object.keys(newErrors).length === 0;
    };

    const validateStep4 = (): boolean => {
        const newErrors: { [key: string]: string } = {};
        if (!formula) newErrors.formula = t('register.formulaRequired');
        setErrors(newErrors);
        return Object.keys(newErrors).length === 0;
    };

    const validateStep5 = (): boolean => {
        const newErrors: { [key: string]: string } = {};
        if (!acceptTermsFinal) newErrors.acceptTermsFinal = t('register.acceptTerms');
        if (!acceptPrivacy) newErrors.acceptPrivacy = t('register.acceptPrivacy');
        setErrors(newErrors);
        return Object.keys(newErrors).length === 0;
    };

    const checkEmailExists = async (emailValue: string) => {
        try {
            const result = await authService.checkEmailExists(emailValue);
            setEmailExists(result.exists);
            if (result.exists) {
                setErrors(prev => ({
                    ...prev,
                    email: t('register.emailExists'),
                }));
            } else {
                setErrors(prev => {
                    const { email: _removed, ...rest } = prev;
                    return rest;
                });
            }
        } catch (error) {
            console.error('Error checking email:', error);
        }
    };

    const checkCompanyName = async (name: string) => {
        if (!name.trim()) return;
        try {
            const result = await authService.checkCompanyNameAvailable(name);
            setCompanyNameAvailable(result.available);
        } catch (error) {
            console.error('Error checking company name:', error);
        }
    };

    const sendEmailCode = async () => {
        if (!email) {
            Alert.alert(t('common.error'), t('register.emailRequired'));
            return;
        }

        // Check if email already exists as registered user
        if (emailExists) {
            Alert.alert(t('common.error'), t('register.emailExists'));
            return;
        }

        setLoading(true);
        try {
            const result = await authService.sendEmailCode(email);
            if (result.success) {
                Alert.alert(t('register.codeSent'), t('register.verificationCodeSentTo', { email }));
            } else if (result.error && result.error.includes('duplicate')) {
                // Handle case where code already exists - delete old one and create new
                try {
                    // Try to resend - the backend will handle deletion of old codes
                    const retryResult = await authService.sendEmailCode(email);
                    if (retryResult.success) {
                        Alert.alert(t('register.codeSent'), t('register.verificationCodeSentTo', { email }));
                    }
                } catch (retryError) {
                    Alert.alert(t('common.error'), t('register.sendCodeFailed'));
                }
            } else {
                Alert.alert(t('common.error'), result.error || t('register.sendCodeFailed'));
            }
        } catch (error: any) {
            console.error('Error sending code:', error);
            Alert.alert(t('common.error'), error.message || t('register.sendCodeFailed'));
        } finally {
            setLoading(false);
        }
    };

    const verifyEmailCode = async (): Promise<boolean> => {
        try {
            const res = await authService.verifyEmailCode(email, verificationCode.trim());
            if (res.success) {
                setEmailVerified(true);
                setErrors({});
                Alert.alert(t('common.success'), t('register.codeVerified'));
                return true;
            } else {
                setErrors({ verificationCode: res.message || t('register.verificationCodeInvalid') });
                return false;
            }
        } catch (e: any) {
            setErrors({ verificationCode: e.message || t('register.verificationFailed') });
            return false;
        }
    };

    const handleNext = async () => {
        if (currentStep === 1 && validateStep1()) {
            setCurrentStep(2);
            // Send verification code automatically
            await sendEmailCode();
        } else if (currentStep === 2 && validateStep2()) {
            const ok = await verifyEmailCode();
            if (ok) {
                setCurrentStep(3);
            }
        } else if (currentStep === 3 && validateStep3()) {
            setCurrentStep(4);
        } else if (currentStep === 4 && validateStep4()) {
            setCurrentStep(5);
        } else if (currentStep === 5 && validateStep5()) {
            await handleRegister();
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
                company_name: companyName,
                legal_form: legalForm,
                country,
                city,
                address,
                formula,
            });

            Alert.alert(t('common.success'), t('register.registrationSuccess'), [
                {
                    text: 'OK',
                    onPress: () => navigation.navigate('Login'),
                },
            ]);
        } catch (error: any) {
            Alert.alert(t('common.error'), error.message || t('register.registrationFailed'));
        } finally {
            setLoading(false);
        }
    };

    const handlePrevious = () => {
        if (currentStep > 1) {
            setCurrentStep(currentStep - 1);
            setErrors({});
        }
    };

    const renderStep = () => {
        switch (currentStep) {
            case 1:
                return (
                    <>
                        <Text style={styles.stepTitle}>{t('register.step1')}</Text>

                        <View style={styles.inputGroup}>
                            <Text style={styles.label}>{t('common.firstName')}</Text>
                            <TextInput
                                style={[styles.input, errors.firstName && styles.inputError]}
                                placeholder={t('common.firstName')}
                                value={firstName}
                                onChangeText={setFirstName}
                                editable={!loading}
                            />
                            {errors.firstName && <Text style={styles.errorText}>{errors.firstName}</Text>}
                        </View>

                        <View style={styles.inputGroup}>
                            <Text style={styles.label}>{t('common.lastName')}</Text>
                            <TextInput
                                style={[styles.input, errors.lastName && styles.inputError]}
                                placeholder={t('common.lastName')}
                                value={lastName}
                                onChangeText={setLastName}
                                editable={!loading}
                            />
                            {errors.lastName && <Text style={styles.errorText}>{errors.lastName}</Text>}
                        </View>

                        <View style={styles.inputGroup}>
                            <Text style={styles.label}>{t('common.email')}</Text>
                            <TextInput
                                style={[styles.input, errors.email && styles.inputError, emailExists && styles.inputError]}
                                placeholder="gmail@example.com"
                                value={email}
                                onChangeText={(text) => {
                                    setEmail(text);
                                    if (text) checkEmailExists(text);
                                }}
                                keyboardType="email-address"
                                autoCapitalize="none"
                                editable={!loading}
                            />
                            {errors.email && <Text style={styles.errorText}>{errors.email}</Text>}
                        </View>

                        <View style={styles.inputGroup}>
                            <Text style={styles.label}>{t('common.phone')}</Text>
                            <TextInput
                                style={[styles.input, errors.phone && styles.inputError]}
                                placeholder="+1234567890"
                                value={phone}
                                onChangeText={setPhone}
                                keyboardType="phone-pad"
                                editable={!loading}
                            />
                            {errors.phone && <Text style={styles.errorText}>{errors.phone}</Text>}
                        </View>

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
                                        {showPassword ? t('register.hide') : t('register.show')}
                                    </Text>
                                </TouchableOpacity>
                            </View>
                            {errors.password && <Text style={styles.errorText}>{errors.password}</Text>}
                        </View>

                        <View style={styles.inputGroup}>
                            <Text style={styles.label}>{t('common.confirmPassword')}</Text>
                            <View style={[styles.passwordContainer, errors.confirmPassword && styles.inputError]}>
                                <TextInput
                                    style={styles.passwordInput}
                                    placeholder="••••••••••••"
                                    value={confirmPassword}
                                    onChangeText={setConfirmPassword}
                                    secureTextEntry={!showConfirmPassword}
                                    editable={!loading}
                                />
                                <TouchableOpacity
                                    onPress={() => setShowConfirmPassword(!showConfirmPassword)}
                                    disabled={loading}
                                >
                                    <Text style={styles.showPasswordText}>
                                        {showConfirmPassword ? t('register.hide') : t('register.show')}
                                    </Text>
                                </TouchableOpacity>
                            </View>
                            {errors.confirmPassword && <Text style={styles.errorText}>{errors.confirmPassword}</Text>}
                        </View>

                        <TouchableOpacity
                            style={styles.checkboxContainer}
                            onPress={() => setAcceptTerms(!acceptTerms)}
                        >
                            <View style={[styles.checkbox, acceptTerms && styles.checkboxChecked]}>
                                {acceptTerms && <Text style={styles.checkmark}>✓</Text>}
                            </View>
                            <Text style={styles.checkboxLabel}>{t('register.acceptTermsLabel')}</Text>
                        </TouchableOpacity>
                        {errors.acceptTerms && <Text style={styles.errorText}>{errors.acceptTerms}</Text>}
                    </>
                );

            case 2:
                return (
                    <>
                        <Text style={styles.stepTitle}>{t('register.step2')}</Text>
                        <Text style={styles.stepDescription}>
                            {t('register.verificationCodeSentTo', { email })}
                        </Text>

                        <View style={styles.inputGroup}>
                            <Text style={styles.label}>{t('register.verificationCodeLabel')}</Text>
                            <TextInput
                                style={[styles.input, errors.verificationCode && styles.inputError]}
                                placeholder="000000"
                                value={verificationCode}
                                onChangeText={setVerificationCode}
                                keyboardType="numeric"
                                maxLength={6}
                                editable={!loading}
                            />
                            {errors.verificationCode && (
                                <Text style={styles.errorText}>{errors.verificationCode}</Text>
                            )}
                        </View>

                        <TouchableOpacity
                            style={[styles.button, styles.secondaryButton]}
                            onPress={sendEmailCode}
                            disabled={loading}
                        >
                            <Text style={styles.secondaryButtonText}>{t('register.resendCode')}</Text>
                        </TouchableOpacity>
                    </>
                );

            case 3:
                return (
                    <>
                        <Text style={styles.stepTitle}>{t('register.step3')}</Text>

                        <View style={styles.inputGroup}>
                            <Text style={styles.label}>{t('register.companyName')}</Text>
                            <TextInput
                                style={[styles.input, errors.companyName && styles.inputError]}
                                placeholder="Acme Corp"
                                value={companyName}
                                onChangeText={(text) => {
                                    setCompanyName(text);
                                    if (text) checkCompanyName(text);
                                }}
                                editable={!loading}
                            />
                            {companyNameAvailable !== null && (
                                <Text style={companyNameAvailable ? styles.successText : styles.errorText}>
                                    {companyNameAvailable ? t('register.companyNameAvailable') : t('register.companyNameNotAvailable')}
                                </Text>
                            )}
                            {errors.companyName && <Text style={styles.errorText}>{errors.companyName}</Text>}
                        </View>

                        <View style={styles.inputGroup}>
                            <Text style={styles.label}>{t('register.legalForm')} *</Text>
                            <TouchableOpacity
                                style={[styles.input, styles.selectInput, errors.legalForm && styles.inputError]}
                                onPress={() => setLegalFormModalVisible(true)}
                                disabled={loading}
                            >
                                <Text style={legalForm ? styles.selectText : styles.selectPlaceholder}>
                                    {legalForm || t('register.selectPlaceholder')}
                                </Text>
                                <Text style={styles.selectArrow}>▼</Text>
                            </TouchableOpacity>
                            {errors.legalForm && <Text style={styles.errorText}>{errors.legalForm}</Text>}
                        </View>

                        <View style={styles.inputGroup}>
                            <Text style={styles.label}>{t('common.country')}</Text>
                            <TextInput
                                style={[styles.input, errors.country && styles.inputError]}
                                placeholder="Morocco"
                                value={country}
                                onChangeText={setCountry}
                                editable={!loading}
                            />
                            {errors.country && <Text style={styles.errorText}>{errors.country}</Text>}
                        </View>

                        <View style={styles.inputGroup}>
                            <Text style={styles.label}>{t('common.city')}</Text>
                            <TextInput
                                style={[styles.input, errors.city && styles.inputError]}
                                placeholder="Casablanca"
                                value={city}
                                onChangeText={setCity}
                                editable={!loading}
                            />
                            {errors.city && <Text style={styles.errorText}>{errors.city}</Text>}
                        </View>

                        <View style={styles.inputGroup}>
                            <Text style={styles.label}>{t('common.address')}</Text>
                            <TextInput
                                style={[styles.input, errors.address && styles.inputError]}
                                placeholder="123 Main St"
                                value={address}
                                onChangeText={setAddress}
                                editable={!loading}
                            />
                            {errors.address && <Text style={styles.errorText}>{errors.address}</Text>}
                        </View>
                    </>
                );

            case 4:
                return (
                    <>
                        <Text style={styles.stepTitle}>{t('register.choosePlan')}</Text>
                        <Text style={styles.stepDescription}>{t('register.planDescription')}</Text>

                        {/* Plan Cards */}
                        <View style={styles.plansGrid}>
                            {planOptions.map((plan) => {
                                const pricing = calculatePricing(plan.id, reductionCode);
                                const isSelected = formula === plan.id;
                                const isCustom = plan.custom;

                                return (
                                    <TouchableOpacity
                                        key={plan.id}
                                        style={[
                                            styles.planCard,
                                            isSelected && styles.planCardSelected,
                                        ]}
                                        onPress={() => {
                                            setFormula(plan.id);
                                            setReductionCode('');
                                            setPaymentDone(false);
                                        }}
                                    >
                                        {isSelected && <View style={styles.radioButton} />}
                                        <Text style={styles.planIcon}>{plan.icon}</Text>
                                        <Text style={styles.planName}>{t(`register.plan_${plan.id}`)}</Text>
                                        <Text style={styles.planPrice}>
                                            {isCustom ? t('register.customQuote') : `${pricing.montantHT} MAD ${t('common.ht')}/an`}
                                        </Text>
                                    </TouchableOpacity>
                                );
                            })}
                        </View>
                        {errors.formula && <Text style={styles.errorText}>{errors.formula}</Text>}

                        {/* Reduction Code Input - Only for non-enterprise */}
                        {formula !== 'enterprise' && formula && (
                            <View style={styles.inputGroup}>
                                <Text style={styles.label}>{t('register.reductionCode')}</Text>
                                <TextInput
                                    style={styles.input}
                                    placeholder="ACCES100"
                                    value={reductionCode}
                                    onChangeText={setReductionCode}
                                    editable={!loading}
                                />
                                {reductionCode === 'ACCES100' && (
                                    <Text style={styles.successText}>
                                        {t('register.freeAccess')}
                                    </Text>
                                )}
                            </View>
                        )}

                        {/* Summary - Only for non-enterprise */}
                        {formula !== 'enterprise' && formula && (
                            <View style={styles.summaryBox}>
                                <Text style={styles.summaryTitle}>{t('register.summary')}</Text>
                                {(() => {
                                    const pricing = calculatePricing(formula, reductionCode);
                                    return (
                                        <View style={styles.summaryContent}>
                                            <View style={styles.summaryRow}>
                                                <Text style={styles.summaryLabel}>{t('register.selectedPlan')}:</Text>
                                                <Text style={styles.summaryValue}>{t(`register.plan_${formula}`)}</Text>
                                            </View>
                                            <View style={styles.summaryRow}>
                                                <Text style={styles.summaryLabel}>{t('register.amountHT')}:</Text>
                                                <Text style={styles.summaryValue}>{pricing.montantHT} MAD</Text>
                                            </View>
                                            <View style={styles.summaryRow}>
                                                <Text style={styles.summaryLabel}>{t('register.vat')}:</Text>
                                                <Text style={styles.summaryValue}>{pricing.tva} MAD</Text>
                                            </View>
                                            {pricing.reduction > 0 && (
                                                <View style={styles.summaryRow}>
                                                    <Text style={styles.summaryLabel}>{t('register.reduction')}:</Text>
                                                    <Text style={[styles.summaryValue, { color: '#00aa00' }]}>{pricing.reduction} MAD</Text>
                                                </View>
                                            )}
                                            <View style={[styles.summaryRow, styles.summaryTotal]}>
                                                <Text style={styles.summaryTotalLabel}>{t('register.totalAmount')}:</Text>
                                                <Text style={styles.summaryTotalValue}>{pricing.montantTTC} MAD</Text>
                                            </View>
                                        </View>
                                    );
                                })()}
                            </View>
                        )}

                        {/* Enterprise Message */}
                        {formula === 'enterprise' && (
                            <View style={styles.enterpriseBox}>
                                <Text style={styles.enterpriseText}>
                                    {t('register.enterpriseMessage')}
                                </Text>
                            </View>
                        )}
                    </>
                );

            case 5:
                return (
                    <>
                        <Text style={styles.stepTitle}>{t('register.step5')}</Text>

                        <View style={styles.confirmationBox}>
                            <Text style={styles.confirmationLabel}>{t('register.confirmationName')}:</Text>
                            <Text style={styles.confirmationValue}>
                                {firstName} {lastName}
                            </Text>

                            <Text style={styles.confirmationLabel}>{t('register.confirmationEmail')}:</Text>
                            <Text style={styles.confirmationValue}>{email}</Text>

                            <Text style={styles.confirmationLabel}>{t('register.confirmationCompany')}:</Text>
                            <Text style={styles.confirmationValue}>{companyName}</Text>

                            <Text style={styles.confirmationLabel}>{t('register.confirmationFormula')}:</Text>
                            <Text style={styles.confirmationValue}>{t(`register.plan_${formula}`)}</Text>
                        </View>

                        <TouchableOpacity
                            style={styles.checkboxContainer}
                            onPress={() => setAcceptTermsFinal(!acceptTermsFinal)}
                        >
                            <View style={[styles.checkbox, acceptTermsFinal && styles.checkboxChecked]}>
                                {acceptTermsFinal && <Text style={styles.checkmark}>✓</Text>}
                            </View>
                            <Text style={styles.checkboxLabel}>{t('register.acceptTermsLabel')}</Text>
                        </TouchableOpacity>
                        {errors.acceptTermsFinal && (
                            <Text style={styles.errorText}>{errors.acceptTermsFinal}</Text>
                        )}

                        <TouchableOpacity
                            style={styles.checkboxContainer}
                            onPress={() => setAcceptPrivacy(!acceptPrivacy)}
                        >
                            <View style={[styles.checkbox, acceptPrivacy && styles.checkboxChecked]}>
                                {acceptPrivacy && <Text style={styles.checkmark}>✓</Text>}
                            </View>
                            <Text style={styles.checkboxLabel}>{t('register.acceptPrivacyLabel')}</Text>
                        </TouchableOpacity>
                        {errors.acceptPrivacy && <Text style={styles.errorText}>{errors.acceptPrivacy}</Text>}
                    </>
                );

            default:
                return null;
        }
    };

    return (
        <ScrollView style={styles.container}>
            <View style={styles.content}>
                <Text style={styles.title}>{t('register.title')}</Text>

                {/* Step Indicator */}
                <View style={styles.stepIndicator}>
                    {[1, 2, 3, 4, 5].map((step) => (
                        <View key={step} style={styles.stepIndicatorItem}>
                            <View
                                style={[
                                    styles.stepDot,
                                    currentStep >= step && styles.stepDotActive,
                                ]}
                            >
                                <Text
                                    style={[
                                        styles.stepNumber,
                                        currentStep >= step && styles.stepNumberActive,
                                    ]}
                                >
                                    {step}
                                </Text>
                            </View>
                            {step < 5 && (
                                <View
                                    style={[
                                        styles.stepLine,
                                        currentStep > step && styles.stepLineActive,
                                    ]}
                                />
                            )}
                        </View>
                    ))}
                </View>

                {/* Form Content */}
                <View style={styles.formContainer}>{renderStep()}</View>

                {/* Navigation Buttons */}
                <View style={styles.buttonContainer}>
                    {currentStep > 1 && (
                        <TouchableOpacity
                            style={[styles.button, styles.secondaryButton]}
                            onPress={handlePrevious}
                            disabled={loading}
                        >
                            <Text style={styles.secondaryButtonText}>{t('common.back')}</Text>
                        </TouchableOpacity>
                    )}
                    <TouchableOpacity
                        style={[styles.button, styles.primaryButton, loading && styles.buttonDisabled]}
                        onPress={handleNext}
                        disabled={loading}
                    >
                        {loading ? (
                            <ActivityIndicator color="#ffffff" />
                        ) : (
                            <Text style={styles.primaryButtonText}>
                                {currentStep === 5 ? 'Create Account' : 'Next'}
                            </Text>
                        )}
                    </TouchableOpacity>
                </View>

                {/* Login Link */}
                <TouchableOpacity onPress={() => navigation.navigate('Login')}>
                    <Text style={styles.loginLink}>
                        {t('register.alreadyHaveAccount')} <Text style={styles.loginLinkBold}>{t('login.signIn')}</Text>
                    </Text>
                </TouchableOpacity>
            </View>

            {/* Legal Form Picker Modal */}
            <Modal
                visible={legalFormModalVisible}
                transparent={true}
                animationType="slide"
                onRequestClose={() => setLegalFormModalVisible(false)}
            >
                <View style={styles.modalOverlay}>
                    <View style={styles.modalContent}>
                        <View style={styles.modalHeader}>
                            <Text style={styles.modalTitle}>{t('register.selectLegalForm')}</Text>
                            <TouchableOpacity onPress={() => setLegalFormModalVisible(false)}>
                                <Text style={styles.modalClose}>✕</Text>
                            </TouchableOpacity>
                        </View>
                        <ScrollView style={styles.modalScroll}>
                            {legalFormOptions.map((option) => (
                                <TouchableOpacity
                                    key={option.value}
                                    style={[
                                        styles.modalOption,
                                        legalForm === option.value && styles.modalOptionSelected,
                                    ]}
                                    onPress={() => {
                                        setLegalForm(option.value);
                                        setLegalFormModalVisible(false);
                                    }}
                                >
                                    <Text
                                        style={[
                                            styles.modalOptionText,
                                            legalForm === option.value && styles.modalOptionTextSelected,
                                        ]}
                                    >
                                        {option.label}
                                    </Text>
                                    {legalForm === option.value && (
                                        <Text style={styles.modalCheckmark}>✓</Text>
                                    )}
                                </TouchableOpacity>
                            ))}
                        </ScrollView>
                    </View>
                </View>
            </Modal>
        </ScrollView>
    );
};

const styles = StyleSheet.create({
    container: {
        flex: 1,
        backgroundColor: '#f5f5f5',
    },
    content: {
        padding: 20,
        paddingBottom: 40,
    },
    title: {
        fontSize: 28,
        fontWeight: 'bold',
        color: '#333',
        marginBottom: 24,
        textAlign: 'center',
    },
    stepIndicator: {
        flexDirection: 'row',
        alignItems: 'center',
        justifyContent: 'center',
        marginBottom: 24,
    },
    stepIndicatorItem: {
        alignItems: 'center',
        flex: 1,
    },
    stepDot: {
        width: 40,
        height: 40,
        borderRadius: 20,
        backgroundColor: '#e0e0e0',
        alignItems: 'center',
        justifyContent: 'center',
        marginBottom: 4,
    },
    stepDotActive: {
        backgroundColor: '#0066cc',
    },
    stepNumber: {
        fontSize: 14,
        fontWeight: '600',
        color: '#999',
    },
    stepNumberActive: {
        color: '#ffffff',
    },
    stepLine: {
        height: 2,
        backgroundColor: '#e0e0e0',
        flex: 1,
        marginHorizontal: -8,
    },
    stepLineActive: {
        backgroundColor: '#0066cc',
    },
    formContainer: {
        backgroundColor: '#ffffff',
        borderRadius: 12,
        padding: 20,
        marginBottom: 20,
        shadowColor: '#000',
        shadowOffset: { width: 0, height: 2 },
        shadowOpacity: 0.1,
        shadowRadius: 4,
        elevation: 3,
    },
    stepTitle: {
        fontSize: 20,
        fontWeight: '600',
        color: '#333',
        marginBottom: 8,
    },
    stepDescription: {
        fontSize: 14,
        color: '#666',
        marginBottom: 20,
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
    input: {
        borderWidth: 1,
        borderColor: '#ddd',
        borderRadius: 8,
        padding: 12,
        fontSize: 16,
        color: '#333',
        backgroundColor: '#fafafa',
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
    successText: {
        color: '#00aa00',
        fontSize: 12,
        marginTop: 4,
    },
    passwordContainer: {
        flexDirection: 'row',
        alignItems: 'center',
        borderWidth: 1,
        borderColor: '#ddd',
        borderRadius: 8,
        paddingRight: 10,
        backgroundColor: '#fafafa',
    },
    passwordInput: {
        flex: 1,
        padding: 12,
        fontSize: 16,
        color: '#333',
    },
    showPasswordText: {
        fontSize: 12,
        color: '#0066cc',
        fontWeight: '600',
    },
    checkboxContainer: {
        flexDirection: 'row',
        alignItems: 'center',
        marginBottom: 12,
    },
    checkbox: {
        width: 20,
        height: 20,
        borderWidth: 1,
        borderColor: '#ddd',
        borderRadius: 4,
        justifyContent: 'center',
        alignItems: 'center',
        marginRight: 8,
        backgroundColor: '#fafafa',
    },
    checkboxChecked: {
        backgroundColor: '#0066cc',
        borderColor: '#0066cc',
    },
    checkmark: {
        color: '#fff',
        fontSize: 12,
        fontWeight: 'bold',
    },
    checkboxLabel: {
        fontSize: 14,
        color: '#333',
        flex: 1,
    },
    formulaContainer: {
        flexDirection: 'row',
        justifyContent: 'space-between',
        gap: 8,
        marginBottom: 16,
    },
    formulaOption: {
        flex: 1,
        borderWidth: 1,
        borderColor: '#ddd',
        borderRadius: 8,
        padding: 16,
        alignItems: 'center',
        backgroundColor: '#fafafa',
    },
    formulaOptionSelected: {
        borderColor: '#0066cc',
        backgroundColor: '#e6f0ff',
    },
    formulaText: {
        fontSize: 14,
        color: '#666',
        fontWeight: '500',
    },
    formulaTextSelected: {
        color: '#0066cc',
        fontWeight: '600',
    },
    confirmationBox: {
        backgroundColor: '#f9f9f9',
        borderRadius: 8,
        padding: 16,
        marginBottom: 20,
        borderLeftWidth: 4,
        borderLeftColor: '#0066cc',
    },
    confirmationLabel: {
        fontSize: 12,
        color: '#999',
        fontWeight: '600',
        marginTop: 8,
    },
    confirmationValue: {
        fontSize: 16,
        color: '#333',
        fontWeight: '500',
        marginTop: 2,
    },
    buttonContainer: {
        flexDirection: 'row',
        gap: 12,
        marginBottom: 20,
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
        borderColor: '#ddd',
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
    selectInput: {
        flexDirection: 'row',
        justifyContent: 'space-between',
        alignItems: 'center',
    },
    selectText: {
        fontSize: 16,
        color: '#333',
    },
    selectPlaceholder: {
        fontSize: 16,
        color: '#999',
    },
    selectArrow: {
        fontSize: 12,
        color: '#666',
    },
    modalOverlay: {
        flex: 1,
        backgroundColor: 'rgba(0, 0, 0, 0.5)',
        justifyContent: 'flex-end',
    },
    modalContent: {
        backgroundColor: '#ffffff',
        borderTopLeftRadius: 20,
        borderTopRightRadius: 20,
        maxHeight: '70%',
        shadowColor: '#000',
        shadowOffset: { width: 0, height: -2 },
        shadowOpacity: 0.25,
        shadowRadius: 10,
        elevation: 10,
    },
    modalHeader: {
        flexDirection: 'row',
        justifyContent: 'space-between',
        alignItems: 'center',
        padding: 20,
        borderBottomWidth: 1,
        borderBottomColor: '#e0e0e0',
    },
    modalTitle: {
        fontSize: 18,
        fontWeight: '600',
        color: '#333',
    },
    modalClose: {
        fontSize: 24,
        color: '#666',
        fontWeight: 'bold',
    },
    modalScroll: {
        maxHeight: 400,
    },
    modalOption: {
        flexDirection: 'row',
        justifyContent: 'space-between',
        alignItems: 'center',
        padding: 16,
        borderBottomWidth: 1,
        borderBottomColor: '#f0f0f0',
    },
    modalOptionSelected: {
        backgroundColor: '#e6f0ff',
    },
    modalOptionText: {
        fontSize: 16,
        color: '#333',
    },
    modalOptionTextSelected: {
        color: '#0066cc',
        fontWeight: '600',
    },
    modalCheckmark: {
        fontSize: 18,
        color: '#0066cc',
        fontWeight: 'bold',
    },
    plansGrid: {
        flexDirection: 'row',
        justifyContent: 'space-between',
        gap: 12,
        marginBottom: 20,
    },
    planCard: {
        flex: 1,
        borderWidth: 2,
        borderColor: '#ddd',
        borderRadius: 16,
        padding: 16,
        alignItems: 'center',
        backgroundColor: '#ffffff',
        shadowColor: '#000',
        shadowOffset: { width: 0, height: 2 },
        shadowOpacity: 0.08,
        shadowRadius: 4,
        elevation: 2,
    },
    planCardSelected: {
        borderColor: '#0066cc',
        backgroundColor: '#e6f0ff',
        shadowColor: '#0066cc',
        shadowOpacity: 0.2,
        shadowRadius: 8,
        elevation: 4,
    },
    radioButton: {
        position: 'absolute',
        top: 12,
        left: 12,
        width: 16,
        height: 16,
        borderRadius: 8,
        backgroundColor: '#0066cc',
    },
    planIcon: {
        fontSize: 32,
        marginBottom: 8,
        marginTop: 4,
    },
    planName: {
        fontSize: 16,
        fontWeight: '600',
        color: '#0066cc',
        marginBottom: 4,
    },
    planPrice: {
        fontSize: 13,
        color: '#666',
        fontWeight: '500',
        textAlign: 'center',
    },
    summaryBox: {
        backgroundColor: '#f9f9f9',
        borderRadius: 12,
        padding: 16,
        marginBottom: 20,
        borderLeftWidth: 4,
        borderLeftColor: '#0066cc',
    },
    summaryTitle: {
        fontSize: 14,
        fontWeight: '600',
        color: '#333',
        marginBottom: 12,
    },
    summaryContent: {
        gap: 8,
    },
    summaryRow: {
        flexDirection: 'row',
        justifyContent: 'space-between',
        alignItems: 'center',
    },
    summaryLabel: {
        fontSize: 13,
        color: '#666',
        fontWeight: '500',
    },
    summaryValue: {
        fontSize: 13,
        color: '#333',
        fontWeight: '500',
    },
    summaryTotal: {
        borderTopWidth: 1,
        borderTopColor: '#e0e0e0',
        paddingTopY: 8,
        marginTop: 4,
    },
    summaryTotalLabel: {
        fontSize: 13,
        color: '#333',
        fontWeight: '600',
    },
    summaryTotalValue: {
        fontSize: 14,
        color: '#0066cc',
        fontWeight: 'bold',
    },
    enterpriseBox: {
        backgroundColor: '#e6f7e6',
        borderRadius: 12,
        padding: 16,
        borderWidth: 1,
        borderColor: '#00aa00',
        marginBottom: 20,
    },
    enterpriseText: {
        color: '#00aa00',
        fontSize: 14,
        textAlign: 'center',
        fontWeight: '500',
    },
});

export default RegisterScreen;
