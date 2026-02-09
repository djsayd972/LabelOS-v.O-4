// LabelOS i18n Context Provider
import { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { translations, languages } from './translations';

const I18nContext = createContext(null);

// Get nested translation value using dot notation
const getNestedValue = (obj, path) => {
  return path.split('.').reduce((current, key) => {
    return current && current[key] !== undefined ? current[key] : null;
  }, obj);
};

// Replace placeholders like {min} or {max} with actual values
const interpolate = (str, values = {}) => {
  if (typeof str !== 'string') return str;
  return str.replace(/{(\w+)}/g, (match, key) => {
    return values[key] !== undefined ? values[key] : match;
  });
};

export const I18nProvider = ({ children }) => {
  // Get saved language or detect from browser
  const getInitialLanguage = () => {
    const saved = localStorage.getItem('labelos_language');
    if (saved && languages[saved]) return saved;
    
    // Detect from browser
    const browserLang = navigator.language.split('-')[0];
    if (languages[browserLang]) return browserLang;
    
    return 'en';
  };

  const [currentLanguage, setCurrentLanguage] = useState(getInitialLanguage);
  const [isRTL, setIsRTL] = useState(false);

  // Update RTL and save preference
  useEffect(() => {
    const lang = languages[currentLanguage];
    setIsRTL(lang?.rtl || false);
    
    // Update document direction
    document.documentElement.dir = lang?.rtl ? 'rtl' : 'ltr';
    document.documentElement.lang = currentLanguage;
    
    // Save preference
    localStorage.setItem('labelos_language', currentLanguage);
  }, [currentLanguage]);

  // Translation function
  const t = useCallback((key, values = {}) => {
    const langTranslations = translations[currentLanguage] || translations.en;
    let value = getNestedValue(langTranslations, key);
    
    // Fallback to English if translation not found
    if (value === null && currentLanguage !== 'en') {
      value = getNestedValue(translations.en, key);
    }
    
    // Return key if still not found
    if (value === null) {
      console.warn(`Translation missing: ${key}`);
      return key;
    }
    
    return interpolate(value, values);
  }, [currentLanguage]);

  // Change language
  const changeLanguage = useCallback((langCode) => {
    if (languages[langCode]) {
      setCurrentLanguage(langCode);
    }
  }, []);

  // Get all available languages
  const getLanguages = useCallback(() => {
    return Object.entries(languages).map(([code, info]) => ({
      code,
      ...info,
    }));
  }, []);

  // Get current language info
  const getCurrentLanguage = useCallback(() => {
    return {
      code: currentLanguage,
      ...languages[currentLanguage],
    };
  }, [currentLanguage]);

  const value = {
    t,
    currentLanguage,
    changeLanguage,
    isRTL,
    getLanguages,
    getCurrentLanguage,
    languages,
  };

  return (
    <I18nContext.Provider value={value}>
      {children}
    </I18nContext.Provider>
  );
};

// Custom hook
export const useI18n = () => {
  const context = useContext(I18nContext);
  if (!context) {
    throw new Error('useI18n must be used within an I18nProvider');
  }
  return context;
};

// HOC for class components (if needed)
export const withI18n = (Component) => {
  return function WrappedComponent(props) {
    const i18n = useI18n();
    return <Component {...props} i18n={i18n} />;
  };
};

export default I18nProvider;
