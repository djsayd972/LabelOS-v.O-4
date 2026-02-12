/**
 * LabelOS Forgot Password Page — Refactored with UI Kit
 * TICKET 2: Apple-level UX, WCAG AA compliant
 */
import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { Mail, ArrowRight, AlertCircle, Building2, CheckCircle, ArrowLeft } from 'lucide-react';
import axios from 'axios';
import './AuthPages.css';

const API = process.env.REACT_APP_BACKEND_URL;

export const ForgotPasswordPage = () => {
  const [email, setEmail] = useState('');
  const [error, setError] = useState('');
  const [success, setSuccess] = useState(false);
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      await axios.post(`${API}/api/auth/password-reset`, { email });
      setSuccess(true);
    } catch (err) {
      setError(err.response?.data?.detail || 'Échec de l\'envoi. Veuillez réessayer.');
    } finally {
      setLoading(false);
    }
  };

  // Success State
  if (success) {
    return (
      <div className="los-auth" data-testid="forgot-password-success">
        <div className="los-auth__container">
          <div className="los-auth__brand">
            <div className="los-auth__logo">
              <Building2 size={28} />
            </div>
            <span className="los-auth__logo-text">LabelOS</span>
          </div>

          <div className="los-auth__card">
            <div className="los-auth__success-icon">
              <CheckCircle size={48} />
            </div>
            <div className="los-auth__header">
              <h1 className="los-auth__title">Email envoyé</h1>
              <p className="los-auth__subtitle">
                Si un compte existe avec l'adresse <strong>{email}</strong>, 
                vous recevrez un lien de réinitialisation dans quelques minutes.
              </p>
            </div>

            <div className="los-auth__footer">
              <p className="los-auth__footer-text">
                Vous n'avez pas reçu l'email ?{' '}
                <button 
                  onClick={() => setSuccess(false)} 
                  className="los-auth__link los-auth__link--button"
                >
                  Renvoyer
                </button>
              </p>
            </div>

            <Link to="/login" className="los-auth__submit los-auth__submit--secondary">
              <ArrowLeft size={18} aria-hidden="true" />
              Retour à la connexion
            </Link>
          </div>

          <Link to="/welcome" className="los-auth__back">
            ← Retour à l'accueil
          </Link>
        </div>

        <div className="los-auth__background" aria-hidden="true">
          <div className="los-auth__gradient" />
          <div className="los-auth__grid" />
        </div>
      </div>
    );
  }

  return (
    <div className="los-auth" data-testid="forgot-password-page">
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
            <h1 className="los-auth__title">Mot de passe oublié ?</h1>
            <p className="los-auth__subtitle">
              Entrez votre email pour recevoir un lien de réinitialisation
            </p>
          </div>

          {/* Error State */}
          {error && (
            <div className="los-auth__alert los-auth__alert--error" role="alert" data-testid="forgot-error">
              <AlertCircle size={16} aria-hidden="true" />
              <span>{error}</span>
            </div>
          )}

          {/* Form */}
          <form onSubmit={handleSubmit} className="los-auth__form">
            {/* Email Field */}
            <div className="los-auth__field">
              <label htmlFor="forgot-email" className="los-auth__label">
                Email
              </label>
              <div className="los-auth__input-wrapper">
                <Mail size={18} className="los-auth__input-icon" aria-hidden="true" />
                <input
                  id="forgot-email"
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="vous@exemple.com"
                  required
                  autoComplete="email"
                  className="los-auth__input"
                  data-testid="forgot-email"
                />
              </div>
            </div>

            {/* Submit Button */}
            <button
              type="submit"
              className="los-auth__submit"
              disabled={loading}
              data-testid="forgot-submit"
            >
              {loading ? (
                <>
                  <span className="los-auth__spinner" aria-hidden="true" />
                  Envoi en cours...
                </>
              ) : (
                <>
                  Envoyer le lien
                  <ArrowRight size={18} aria-hidden="true" />
                </>
              )}
            </button>
          </form>

          {/* Footer */}
          <div className="los-auth__footer">
            <Link to="/login" className="los-auth__link los-auth__link--back">
              <ArrowLeft size={14} />
              Retour à la connexion
            </Link>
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

export default ForgotPasswordPage;
