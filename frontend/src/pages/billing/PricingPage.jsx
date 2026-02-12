/**
 * LabelOS Pricing Page — Refactored with UI Kit
 * TICKET 2: Apple-level UX, WCAG AA compliant
 */
import React, { useState, useEffect } from 'react';
import { useNavigate, useSearchParams, Link } from 'react-router-dom';
import { useAuth } from '@/components/Auth';
import { 
  Check, CreditCard, Zap, Building2, Crown, ArrowLeft, 
  AlertCircle, Loader2, Shield, Sparkles 
} from 'lucide-react';
import './PricingPageRefactored.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

export const PricingPage = () => {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const { user, token } = useAuth();
  const [plans, setPlans] = useState([]);
  const [loading, setLoading] = useState(true);
  const [checkingPayment, setCheckingPayment] = useState(false);
  const [processingPlan, setProcessingPlan] = useState(null);
  const [error, setError] = useState(null);
  
  const sessionId = searchParams.get('session_id');

  useEffect(() => {
    fetchPlans();
  }, []);

  useEffect(() => {
    if (sessionId && token) {
      checkPaymentStatus(sessionId);
    }
  }, [sessionId, token]);

  const fetchPlans = async () => {
    try {
      const res = await fetch(`${API_URL}/api/billing/plans`);
      const data = await res.json();
      setPlans(data.plans || []);
    } catch (err) {
      setError('Erreur lors du chargement des plans');
    } finally {
      setLoading(false);
    }
  };

  const checkPaymentStatus = async (sid) => {
    if (!token) return;
    setCheckingPayment(true);
    
    try {
      let attempts = 0;
      const maxAttempts = 5;
      
      const poll = async () => {
        attempts++;
        const res = await fetch(`${API_URL}/api/billing/checkout/status/${sid}`, {
          headers: { 'Authorization': `Bearer ${token}` }
        });
        const data = await res.json();
        
        if (data.payment_status === 'paid') {
          navigate('/create-workspace');
          return;
        } else if (data.status === 'expired' || attempts >= maxAttempts) {
          setError('Session de paiement expirée. Veuillez réessayer.');
          setCheckingPayment(false);
          return;
        }
        
        setTimeout(poll, 2000);
      };
      
      await poll();
    } catch (err) {
      setError('Erreur lors de la vérification du paiement');
      setCheckingPayment(false);
    }
  };

  const handleSubscribe = async (planId) => {
    if (!token) {
      navigate('/register');
      return;
    }

    setProcessingPlan(planId);
    setError(null);

    try {
      const res = await fetch(`${API_URL}/api/billing/checkout/subscription`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({
          plan_id: planId,
          origin_url: window.location.origin
        })
      });

      if (!res.ok) {
        const errData = await res.json();
        throw new Error(errData.detail || 'Erreur lors de la création du checkout');
      }

      const data = await res.json();
      window.location.href = data.checkout_url;
    } catch (err) {
      setError(err.message);
      setProcessingPlan(null);
    }
  };

  const getPlanIcon = (planId) => {
    const icons = {
      trial: <Zap size={24} />,
      starter: <Building2 size={24} />,
      pro: <Crown size={24} />,
      enterprise: <Sparkles size={24} />,
    };
    return icons[planId] || <CreditCard size={24} />;
  };

  // Loading State
  if (loading || checkingPayment) {
    return (
      <div className="los-pricing" data-testid="pricing-loading">
        <div className="los-pricing__loading">
          <div className="los-pricing__spinner" aria-hidden="true" />
          <p>{checkingPayment ? 'Vérification du paiement...' : 'Chargement des plans...'}</p>
        </div>
      </div>
    );
  }

  return (
    <div className="los-pricing" data-testid="pricing-page">
      <div className="los-pricing__container">
        {/* Header */}
        <header className="los-pricing__header">
          <Link to="/welcome" className="los-pricing__back" data-testid="pricing-back-btn">
            <ArrowLeft size={18} />
            Retour
          </Link>
          
          <div className="los-pricing__brand">
            <div className="los-pricing__logo">
              <Building2 size={28} />
            </div>
            <span className="los-pricing__logo-text">LabelOS</span>
          </div>

          <h1 className="los-pricing__title">Choisissez votre plan</h1>
          <p className="los-pricing__subtitle">
            Infrastructure souveraine pour labels professionnels.
            <br />
            Annulation possible à tout moment.
          </p>
        </header>

        {/* Error Alert */}
        {error && (
          <div className="los-pricing__alert" role="alert" data-testid="pricing-error">
            <AlertCircle size={18} aria-hidden="true" />
            <span>{error}</span>
          </div>
        )}

        {/* Plans Grid */}
        <div className="los-pricing__grid" data-testid="plans-grid">
          {plans.map((plan) => (
            <article 
              key={plan.id}
              className={`los-pricing__card ${plan.id === 'pro' ? 'los-pricing__card--recommended' : ''}`}
              data-testid={`plan-card-${plan.id}`}
            >
              {plan.id === 'pro' && (
                <div className="los-pricing__badge" aria-label="Plan recommandé">
                  <Crown size={12} />
                  Recommandé
                </div>
              )}
              
              <div className="los-pricing__card-header">
                <div className="los-pricing__card-icon">
                  {getPlanIcon(plan.id)}
                </div>
                <h2 className="los-pricing__card-name">{plan.name}</h2>
                <p className="los-pricing__card-desc">{plan.description}</p>
              </div>

              <div className="los-pricing__card-price">
                {plan.price === 0 ? (
                  <>
                    <span className="los-pricing__price">Gratuit</span>
                    <span className="los-pricing__period">{plan.duration_days} jours</span>
                  </>
                ) : (
                  <>
                    <span className="los-pricing__price">{plan.price}€</span>
                    <span className="los-pricing__period">
                      /{plan.duration_days === 365 ? 'an' : 'mois'}
                    </span>
                  </>
                )}
              </div>

              <ul className="los-pricing__features" aria-label={`Fonctionnalités du plan ${plan.name}`}>
                {plan.features.map((feature, idx) => (
                  <li key={idx} className="los-pricing__feature">
                    <Check size={16} className="los-pricing__check" aria-hidden="true" />
                    <span>{feature}</span>
                  </li>
                ))}
              </ul>

              <button
                className={`los-pricing__button ${plan.id === 'pro' ? 'los-pricing__button--primary' : ''}`}
                onClick={() => handleSubscribe(plan.id)}
                disabled={processingPlan === plan.id}
                aria-busy={processingPlan === plan.id}
                data-testid={`subscribe-btn-${plan.id}`}
              >
                {processingPlan === plan.id ? (
                  <>
                    <Loader2 className="los-pricing__btn-spinner" aria-hidden="true" />
                    Chargement...
                  </>
                ) : (
                  <>
                    <CreditCard size={18} aria-hidden="true" />
                    {plan.is_trial ? 'Commencer l\'essai' : 'Souscrire'}
                  </>
                )}
              </button>

              {plan.requires_card && (
                <p className="los-pricing__card-notice">
                  <CreditCard size={14} aria-hidden="true" />
                  Carte bancaire requise
                </p>
              )}
            </article>
          ))}
        </div>

        {/* Trust Badges */}
        <div className="los-pricing__trust">
          <div className="los-pricing__trust-item">
            <Shield size={20} />
            <span>Paiement sécurisé par Stripe</span>
          </div>
          <div className="los-pricing__trust-item">
            <Check size={20} />
            <span>Annulation sans frais</span>
          </div>
          <div className="los-pricing__trust-item">
            <Building2 size={20} />
            <span>Export LCX garanti</span>
          </div>
        </div>

        {/* Footer */}
        <footer className="los-pricing__footer">
          <p>
            Questions ? Contactez-nous à{' '}
            <a href="mailto:support@labelos.io">support@labelos.io</a>
          </p>
        </footer>
      </div>

      {/* Background */}
      <div className="los-pricing__background" aria-hidden="true">
        <div className="los-pricing__gradient" />
      </div>
    </div>
  );
};

export default PricingPage;
