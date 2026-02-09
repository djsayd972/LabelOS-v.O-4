// Language Switcher Component for LabelOS
import { useState, useRef, useEffect } from 'react';
import { useI18n } from '@/i18n';
import { Globe, Check, ChevronDown } from 'lucide-react';
import './LanguageSwitcher.css';

export const LanguageSwitcher = ({ variant = 'dropdown' }) => {
  const { currentLanguage, changeLanguage, getLanguages, getCurrentLanguage } = useI18n();
  const [isOpen, setIsOpen] = useState(false);
  const dropdownRef = useRef(null);
  
  const languages = getLanguages();
  const current = getCurrentLanguage();

  // Close dropdown when clicking outside
  useEffect(() => {
    const handleClickOutside = (event) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target)) {
        setIsOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const handleSelect = (langCode) => {
    changeLanguage(langCode);
    setIsOpen(false);
  };

  if (variant === 'buttons') {
    return (
      <div className="language-switcher-buttons" data-testid="language-switcher">
        {languages.map((lang) => (
          <button
            key={lang.code}
            className={`lang-btn ${currentLanguage === lang.code ? 'active' : ''}`}
            onClick={() => changeLanguage(lang.code)}
            data-testid={`lang-btn-${lang.code}`}
            title={lang.nativeName}
          >
            <span className="lang-flag">{lang.flag}</span>
            <span className="lang-code">{lang.code.toUpperCase()}</span>
          </button>
        ))}
      </div>
    );
  }

  return (
    <div className="language-switcher-dropdown" ref={dropdownRef} data-testid="language-switcher">
      <button 
        className="lang-dropdown-trigger"
        onClick={() => setIsOpen(!isOpen)}
        data-testid="lang-dropdown-trigger"
      >
        <Globe size={18} />
        <span className="lang-flag">{current.flag}</span>
        <span className="lang-name">{current.nativeName}</span>
        <ChevronDown size={16} className={`chevron ${isOpen ? 'open' : ''}`} />
      </button>
      
      {isOpen && (
        <div className="lang-dropdown-menu" data-testid="lang-dropdown-menu">
          {languages.map((lang) => (
            <button
              key={lang.code}
              className={`lang-dropdown-item ${currentLanguage === lang.code ? 'active' : ''}`}
              onClick={() => handleSelect(lang.code)}
              data-testid={`lang-option-${lang.code}`}
            >
              <span className="lang-flag">{lang.flag}</span>
              <span className="lang-info">
                <span className="lang-native">{lang.nativeName}</span>
                <span className="lang-english">{lang.name}</span>
              </span>
              {currentLanguage === lang.code && <Check size={16} className="check-icon" />}
            </button>
          ))}
        </div>
      )}
    </div>
  );
};

// Compact version for header
export const LanguageSwitcherCompact = () => {
  const { currentLanguage, changeLanguage, getLanguages, getCurrentLanguage } = useI18n();
  const [isOpen, setIsOpen] = useState(false);
  const dropdownRef = useRef(null);
  
  const languages = getLanguages();
  const current = getCurrentLanguage();

  useEffect(() => {
    const handleClickOutside = (event) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target)) {
        setIsOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const handleSelect = (langCode) => {
    changeLanguage(langCode);
    setIsOpen(false);
  };

  return (
    <div className="lang-compact" ref={dropdownRef} data-testid="language-switcher-compact">
      <button 
        className="header-btn lang-compact-btn"
        onClick={() => setIsOpen(!isOpen)}
        title="Change Language"
        data-testid="lang-compact-trigger"
      >
        <Globe size={18} />
        <span className="lang-compact-code">{current.code.toUpperCase()}</span>
      </button>
      
      {isOpen && (
        <div className="lang-compact-menu" data-testid="lang-compact-menu">
          {languages.map((lang) => (
            <button
              key={lang.code}
              className={`lang-compact-item ${currentLanguage === lang.code ? 'active' : ''}`}
              onClick={() => handleSelect(lang.code)}
              data-testid={`lang-compact-${lang.code}`}
            >
              <span className="lang-flag">{lang.flag}</span>
              <span className="lang-native">{lang.nativeName}</span>
              {currentLanguage === lang.code && <Check size={14} />}
            </button>
          ))}
        </div>
      )}
    </div>
  );
};

export default LanguageSwitcher;
