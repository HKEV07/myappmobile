import React, { createContext, useState, useEffect, ReactNode } from 'react';
import { useTranslation } from 'react-i18next';
import { getLocales } from 'react-native-localize';
import AsyncStorage from '@react-native-async-storage/async-storage';

export type LanguageContextType = {
    currentLanguage: string;
    changeLanguage: (lang: string) => Promise<void>;
    supportedLanguages: { code: string; name: string }[];
};

export const LanguageContext = createContext<LanguageContextType | undefined>(undefined);

interface LanguageProviderProps {
    children: ReactNode;
}

export const LanguageProvider: React.FC<LanguageProviderProps> = ({ children }) => {
    const { i18n } = useTranslation();
    const [currentLanguage, setCurrentLanguage] = useState<string>(i18n.language);

    const supportedLanguages = [
        { code: 'en', name: 'English' },
        { code: 'fr', name: 'Français' },
    ];

    useEffect(() => {
        initializeLanguage();
    }, []);

    const initializeLanguage = async () => {
        try {
            // Check if user has saved a language preference
            const savedLanguage = await AsyncStorage.getItem('language_preference');

            if (savedLanguage) {
                await i18n.changeLanguage(savedLanguage);
                setCurrentLanguage(savedLanguage);
            } else {
                // Detect device language
                const deviceLanguage = getLocales()[0]?.languageCode || 'en';

                // Check if device language is supported
                const isSupportedLanguage = supportedLanguages.some(lang => lang.code === deviceLanguage);

                if (isSupportedLanguage) {
                    await i18n.changeLanguage(deviceLanguage);
                    setCurrentLanguage(deviceLanguage);
                    await AsyncStorage.setItem('language_preference', deviceLanguage);
                } else {
                    // Default to English if not supported
                    await i18n.changeLanguage('en');
                    setCurrentLanguage('en');
                }
            }
        } catch (error) {
            console.error('Error initializing language:', error);
        }
    };

    const changeLanguage = async (lang: string) => {
        try {
            await i18n.changeLanguage(lang);
            setCurrentLanguage(lang);
            await AsyncStorage.setItem('language_preference', lang);
        } catch (error) {
            console.error('Error changing language:', error);
        }
    };

    return (
        <LanguageContext.Provider value={{ currentLanguage, changeLanguage, supportedLanguages }}>
            {children}
        </LanguageContext.Provider>
    );
};

export const useLanguage = () => {
    const context = React.useContext(LanguageContext);
    if (!context) {
        throw new Error('useLanguage must be used within a LanguageProvider');
    }
    return context;
};
