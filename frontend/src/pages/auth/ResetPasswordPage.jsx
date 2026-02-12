/**
 * LabelOS Reset Password Page — Refactored with UI Kit
 * TICKET 2: Apple-level UX, WCAG AA compliant
 */
import React, { useState } from 'react';
import { useNavigate, Link, useSearchParams } from 'react-router-dom';
import { Lock, Eye, EyeOff, ArrowRight, AlertCircle, Building2, CheckCircle, Check } from 'lucide-react';
import axios from 'axios';
import './AuthPages.css';

const API = process.env.REACT_APP_BACKEND_URL;

export const ResetPasswordPage = () => {
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState(false);
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const token = searchParams.get('token');

  const passwordRequirements = [
    { met: password.length >= 8, label: '8 caractères minimum' },
    { met: /[A-Z]/.test(password), label: 'Une majuscule' },
    { met: /[0-9]/.test(password), label: 'Un chiffre' },
  ];

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (!token) {
      setError('Lien de réinitialisation invalide. Veuillez en demander un nouveau.');
      return;
    }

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
      await axios.post(`${API}/api/auth/password-reset/confirm`, { 
        token, 
        new_password: password 
      });
      setSuccess(true);
      setTimeout(() => navigate('/login'), 3000);
    } catch (err) {
      setError(err.response?.data?.detail || 'Échec de la réinitialisation. Le lien a peut-être expiré.');
    } finally {
      setLoading(false);
    }
  };

  // Success State
  if (success) {
    return (
      <div className="los-auth" data-testid="reset-password-success">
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
              <h1 className="los-auth__title">Mot de passe réinitialisé</h1>
              <p className="los-auth__subtitle">
                Votre mot de passe a été mis à jour avec succès. 
                Vous allez être redirigé vers la page de connexion...
              </p>
            </div>

            <Link to="/login" className="los-auth__submit">
              Se connecter
              <ArrowRight size={18} aria-hidden="true" />
            </Link>
          </div>
        </div>

        <div className="los-auth__background" aria-hidden="true">
          <div className="los-auth__gradient" />
          <div className="los-auth__grid" />
        </div>
      </div>
    );
  }

  // Invalid Token State
  if (!token) {
    return (
      <div className="los-auth" data-testid="reset-password-invalid">
        <div className="los-auth__container">
          <div className="los-auth__brand">
            <div className="los-auth__logo">
              <Building2 size={28} />
            </div>
            <span className="los-auth__logo-text">LabelOS</span>
          </div>

          <div className="los-auth__card">
            <div className="los-auth__alert los-auth__alert--error" role="alert">
              <AlertCircle size={16} aria-hidden="true" />
              <span>Lien de réinitialisation invalide ou expiré</span>
            </div>
            <div className="los-auth__header">
              <h1 className="los-auth__title">Lien invalide</h1>
              <p className="los-auth__subtitle">
                Ce lien de réinitialisation n'est plus valide. 
                Veuillez en demander un nouveau.
              </p>
            </div>

            <Link to="/forgot-password" className="los-auth__submit">
              Demander un nouveau lien
              <ArrowRight size={18} aria-hidden="true" />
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
    <div className="los-auth" data-testid="reset-password-page">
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
            <h1 className="los-auth__title">Nouveau mot de passe</h1>
            <p className="los-auth__subtitle">
              Choisissez un nouveau mot de passe pour votre compte
            </p>
          </div>

          {/* Error State */}
          {error && (
            <div className="los-auth__alert los-auth__alert--error" role="alert" data-testid="reset-error">
              <AlertCircle size={16} aria-hidden="true" />
              <span>{error}</span>
            </div>
          )}

          {/* Form */}
          <form onSubmit={handleSubmit} className="los-auth__form">
            {/* Password Field */}
            <div className="los-auth__field">
              <label htmlFor="reset-password" className="los-auth__label">
                Nouveau mot de passe
              </label>
              <div className="los-auth__input-wrapper">
                <Lock size={18} className="los-auth__input-icon" aria-hidden="true" />
                <input
                  id="reset-password"
                  type={showPassword ? 'text' : 'password'}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Min. 8 caractères"
                  required
                  autoComplete="new-password"
                  className="los-auth__input"
                  data-testid="reset-password"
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
              <label htmlFor="reset-confirm" className="los-auth__label">
                Confirmer le mot de passe
              </label>
              <div className="los-auth__input-wrapper">
                <Lock size={18} className="los-auth__input-icon" aria-hidden="true" />
                <input
                  id="reset-confirm"
                  type={showPassword ? 'text' : 'password'}
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  placeholder="Confirmer votre mot de passe"
                  required
                  autoComplete="new-password"
                  className="los-auth__input"
                  data-testid="reset-confirm"
                />
              </div>
            </div>

            {/* Submit Button */}
            <button
              type="submit"
              className="los-auth__submit"
              disabled={loading}
              data-testid="reset-submit"
            >
              {loading ? (
                <>
                  <span className="los-auth__spinner" aria-hidden="true" />
                  Réinitialisation...
                </>
              ) : (
                <>
                  Réinitialiser le mot de passe
                  <ArrowRight size={18} aria-hidden="true" />
                </>
              )}
            </button>
          </form>

          {/* Footer */}
          <div className="los-auth__footer">
            <Link to="/login" className="los-auth__link">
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

export default ResetPasswordPage;
