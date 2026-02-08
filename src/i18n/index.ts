import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';
import { getLocales } from 'react-native-localize';
import en from './locales/en.json';
import fr from './locales/fr.json';

// Get device language
const deviceLanguage = getLocales()[0]?.languageCode || 'en';
const supportedLanguages = ['en', 'fr'];
const initialLanguage = supportedLanguages.includes(deviceLanguage) ? deviceLanguage : 'en';

i18n
  .use(initReactI18next)
  .init({
    compatibilityJSON: 'v3',
    resources: {
      en: { translation: en },
      fr: { translation: fr },
    },
    lng: initialLanguage, // Use device language if supported
    fallbackLng: 'en', // Fallback to English
    interpolation: {
      escapeValue: false,
    },
  });

export default i18n;
