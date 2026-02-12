/**
 * LabelOS Login Page — Refactored with UI Kit
 * TICKET 2: Apple-level UX, WCAG AA compliant
 */
import React, { useState, useEffect } from 'react';
import { useNavigate, useLocation, Link } from 'react-router-dom';
import { Mail, Lock, Eye, EyeOff, ArrowRight, AlertCircle, Building2 } from 'lucide-react';
import { useAuth } from '@/components/Auth';
import './AuthPages.css';

export const LoginPage = () => {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const { login, isAuthenticated } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  useEffect(() => {
    if (isAuthenticated) {
      const from = location.state?.from?.pathname || '/';
      navigate(from, { replace: true });
    }
  }, [isAuthenticated, navigate, location]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      await login(email, password);
      const from = location.state?.from?.pathname || '/';
      navigate(from, { replace: true });
    } catch (err) {
      setError(err.response?.data?.detail || 'Identifiants invalides. Veuillez réessayer.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="los-auth" data-testid="login-page">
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
            <h1 className="los-auth__title">Connexion</h1>
            <p className="los-auth__subtitle">Accédez à votre espace de travail</p>
          </div>

          {/* Error State */}
          {error && (
            <div className="los-auth__alert los-auth__alert--error" role="alert" data-testid="login-error">
              <AlertCircle size={16} aria-hidden="true" />
              <span>{error}</span>
            </div>
          )}

          {/* Form */}
          <form onSubmit={handleSubmit} className="los-auth__form">
            {/* Email Field */}
            <div className="los-auth__field">
              <label htmlFor="login-email" className="los-auth__label">
                Email
              </label>
              <div className="los-auth__input-wrapper">
                <Mail size={18} className="los-auth__input-icon" aria-hidden="true" />
                <input
                  id="login-email"
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="vous@exemple.com"
                  required
                  autoComplete="email"
                  className="los-auth__input"
                  data-testid="login-email"
                  aria-describedby={error ? 'login-error' : undefined}
                />
              </div>
            </div>

            {/* Password Field */}
            <div className="los-auth__field">
              <div className="los-auth__label-row">
                <label htmlFor="login-password" className="los-auth__label">
                  Mot de passe
                </label>
                <Link to="/forgot-password" className="los-auth__forgot-link" data-testid="forgot-password-link">
                  Mot de passe oublié ?
                </Link>
              </div>
              <div className="los-auth__input-wrapper">
                <Lock size={18} className="los-auth__input-icon" aria-hidden="true" />
                <input
                  id="login-password"
                  type={showPassword ? 'text' : 'password'}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  required
                  autoComplete="current-password"
                  className="los-auth__input"
                  data-testid="login-password"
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
            </div>

            {/* Submit Button */}
            <button
              type="submit"
              className="los-auth__submit"
              disabled={loading}
              data-testid="login-submit"
            >
              {loading ? (
                <>
                  <span className="los-auth__spinner" aria-hidden="true" />
                  Connexion...
                </>
              ) : (
                <>
                  Se connecter
                  <ArrowRight size={18} aria-hidden="true" />
                </>
              )}
            </button>
          </form>

          {/* Footer */}
          <div className="los-auth__footer">
            <p className="los-auth__footer-text">
              Pas encore de compte ?{' '}
              <Link to="/register" className="los-auth__link">
                Créer un compte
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

export default LoginPage;
