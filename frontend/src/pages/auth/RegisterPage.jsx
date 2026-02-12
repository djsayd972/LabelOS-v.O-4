/**
 * LabelOS Register Page — Refactored with UI Kit
 * TICKET 2: Apple-level UX, WCAG AA compliant
 */
import React, { useState, useEffect } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { Mail, Lock, Eye, EyeOff, ArrowRight, AlertCircle, User, Building2, Check } from 'lucide-react';
import { useAuth } from '@/components/Auth';
import './AuthPages.css';

export const RegisterPage = () => {
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const { register, isAuthenticated } = useAuth();
  const navigate = useNavigate();

  useEffect(() => {
    if (isAuthenticated) {
      navigate('/pricing', { replace: true });
    }
  }, [isAuthenticated, navigate]);

  const passwordRequirements = [
    { met: password.length >= 8, label: '8 caractères minimum' },
    { met: /[A-Z]/.test(password), label: 'Une majuscule' },
    { met: /[0-9]/.test(password), label: 'Un chiffre' },
  ];

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (password !== confirmPassword) {
      setError('Les mots de passe ne correspondent pas');
      return;
    }

    if (password.length < 8) {
      setError('Le mot de passe doit contenir au moins 8 caractères');
      return;
    }

    setLoading(true);

    try {
      await register(email, password, name);
      // Redirect to pricing for new users
      navigate('/pricing', { replace: true });
    } catch (err) {
      setError(err.response?.data?.detail || 'Échec de l\'inscription. Veuillez réessayer.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="los-auth" data-testid="register-page">
      <div className="los-auth__container">
        {/* Brand Header */}
        <div className="los-auth__brand">
          <div className="los-auth__logo">
            <Building2 size={28} />
          </div>
          <span className="los-auth__logo-text">LabelOS</span>
        </div>

        {/* Auth Card */}
        <div className="los-auth__card">
          <div className="los-auth__header">
            <h1 className="los-auth__title">Créer un compte</h1>
            <p className="los-auth__subtitle">Commencez votre essai gratuit de 14 jours</p>
          </div>

          {/* Error State */}
          {error && (
            <div className="los-auth__alert los-auth__alert--error" role="alert" data-testid="register-error">
              <AlertCircle size={16} aria-hidden="true" />
              <span>{error}</span>
            </div>
          )}

          {/* Form */}
          <form onSubmit={handleSubmit} className="los-auth__form">
            {/* Name Field */}
            <div className="los-auth__field">
              <label htmlFor="register-name" className="los-auth__label">
                Nom complet
              </label>
              <div className="los-auth__input-wrapper">
                <User size={18} className="los-auth__input-icon" aria-hidden="true" />
                <input
                  id="register-name"
                  type="text"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Jean Dupont"
                  required
                  autoComplete="name"
                  className="los-auth__input"
                  data-testid="register-name"
                />
              </div>
            </div>

            {/* Email Field */}
            <div className="los-auth__field">
              <label htmlFor="register-email" className="los-auth__label">
                Email
              </label>
              <div className="los-auth__input-wrapper">
                <Mail size={18} className="los-auth__input-icon" aria-hidden="true" />
                <input
                  id="register-email"
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="vous@exemple.com"
                  required
                  autoComplete="email"
                  className="los-auth__input"
                  data-testid="register-email"
                />
              </div>
            </div>

            {/* Password Field */}
            <div className="los-auth__field">
              <label htmlFor="register-password" className="los-auth__label">
                Mot de passe
              </label>
              <div className="los-auth__input-wrapper">
                <Lock size={18} className="los-auth__input-icon" aria-hidden="true" />
                <input
                  id="register-password"
                  type={showPassword ? 'text' : 'password'}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Min. 8 caractères"
                  required
                  autoComplete="new-password"
                  className="los-auth__input"
                  data-testid="register-password"
                />
                <button
                  type="button"
                  className="los-auth__toggle-password"
                  onClick={() => setShowPassword(!showPassword)}
                  aria-label={showPassword ? 'Masquer le mot de passe' : 'Afficher le mot de passe'}
                >
                  {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                </button>
              </div>
              
              {/* Password Requirements */}
              {password.length > 0 && (
                <div className="los-auth__requirements" aria-label="Exigences du mot de passe">
                  {passwordRequirements.map((req, i) => (
                    <div 
                      key={i} 
                      className={`los-auth__requirement ${req.met ? 'los-auth__requirement--met' : ''}`}
                    >
                      <Check size={12} aria-hidden="true" />
                      <span>{req.label}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Confirm Password Field */}
            <div className="los-auth__field">
              <label htmlFor="register-confirm" className="los-auth__label">
                Confirmer le mot de passe
              </label>
              <div className="los-auth__input-wrapper">
                <Lock size={18} className="los-auth__input-icon" aria-hidden="true" />
                <input
                  id="register-confirm"
                  type={showPassword ? 'text' : 'password'}
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  placeholder="Confirmer votre mot de passe"
                  required
                  autoComplete="new-password"
                  className="los-auth__input"
                  data-testid="register-confirm"
                />
              </div>
            </div>

            {/* Submit Button */}
            <button
              type="submit"
              className="los-auth__submit"
              disabled={loading}
              data-testid="register-submit"
            >
              {loading ? (
                <>
                  <span className="los-auth__spinner" aria-hidden="true" />
                  Création en cours...
                </>
              ) : (
                <>
                  Créer mon compte
                  <ArrowRight size={18} aria-hidden="true" />
                </>
              )}
            </button>
          </form>

          {/* Terms */}
          <p className="los-auth__terms">
            En créant un compte, vous acceptez nos{' '}
            <Link to="/terms">Conditions d'utilisation</Link> et notre{' '}
            <Link to="/privacy">Politique de confidentialité</Link>
          </p>

          {/* Footer */}
          <div className="los-auth__footer">
            <p className="los-auth__footer-text">
              Déjà un compte ?{' '}
              <Link to="/login" className="los-auth__link">
                Se connecter
              </Link>
            </p>
          </div>
        </div>

        {/* Back to Welcome */}
        <Link to="/welcome" className="los-auth__back">
          ← Retour à l'accueil
        </Link>
      </div>

      {/* Decorative Background */}
      <div className="los-auth__background" aria-hidden="true">
        <div className="los-auth__gradient" />
        <div className="los-auth__grid" />
      </div>
    </div>
  );
};

export default RegisterPage;
