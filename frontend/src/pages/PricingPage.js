// LabelOS - Pricing Page
// Stripe subscription checkout before workspace access
import React, { useState, useEffect } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { Check, CreditCard, Zap, Building2, Crown, ArrowLeft, Loader2 } from 'lucide-react';
import './PricingPage.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

const PricingPage = () => {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const { user, token } = useAuth();
  const [plans, setPlans] = useState([]);
  const [creditPackages, setCreditPackages] = useState([]);
  const [loading, setLoading] = useState(true);
  const [checkingPayment, setCheckingPayment] = useState(false);
  const [selectedPlan, setSelectedPlan] = useState(null);
  const [processingPlan, setProcessingPlan] = useState(null);
  const [error, setError] = useState(null);
  
  // Check if returning from Stripe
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
      setCreditPackages(data.credit_packages || []);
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
      // Poll for payment status
      let attempts = 0;
      const maxAttempts = 5;
      
      const poll = async () => {
        attempts++;
        const res = await fetch(`${API_URL}/api/billing/checkout/status/${sid}`, {
          headers: { 'Authorization': `Bearer ${token}` }
        });
        const data = await res.json();
        
        if (data.payment_status === 'paid') {
          // Payment successful - redirect to create workspace
          navigate('/create-workspace');
          return;
        } else if (data.status === 'expired' || attempts >= maxAttempts) {
          setError('Session de paiement expirée. Veuillez réessayer.');
          setCheckingPayment(false);
          return;
        }
        
        // Continue polling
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
      
      // Redirect to Stripe Checkout
      window.location.href = data.checkout_url;
    } catch (err) {
      setError(err.message);
      setProcessingPlan(null);
    }
  };

  const getPlanIcon = (planId) => {
    switch (planId) {
      case 'trial': return <Zap className="plan-icon" />;
      case 'starter': return <Building2 className="plan-icon" />;
      case 'pro': return <Crown className="plan-icon" />;
      case 'enterprise': return <Crown className="plan-icon enterprise" />;
      default: return <CreditCard className="plan-icon" />;
    }
  };

  if (loading) {
    return (
      <div className="pricing-page">
        <div className="pricing-loading">
          <Loader2 className="spinner" />
          <p>Chargement des plans...</p>
        </div>
      </div>
    );
  }

  if (checkingPayment) {
    return (
      <div className="pricing-page">
        <div className="pricing-loading">
          <Loader2 className="spinner" />
          <p>Vérification du paiement...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="pricing-page" data-testid="pricing-page">
      <div className="pricing-container">
        {/* Header */}
        <div className="pricing-header">
          <button 
            className="back-btn"
            onClick={() => navigate('/welcome')}
            data-testid="pricing-back-btn"
          >
            <ArrowLeft size={20} />
            Retour
          </button>
          
          <h1>Choisissez votre plan</h1>
          <p className="subtitle">
            Inscription bancaire requise pour accéder à LabelOS.
            <br />
            Annulation possible à tout moment.
          </p>
        </div>

        {error && (
          <div className="pricing-error" data-testid="pricing-error">
            {error}
          </div>
        )}

        {/* Plans Grid */}
        <div className="plans-grid" data-testid="plans-grid">
          {plans.map((plan) => (
            <div 
              key={plan.id}
              className={`plan-card ${plan.id === 'pro' ? 'recommended' : ''} ${selectedPlan === plan.id ? 'selected' : ''}`}
              onClick={() => setSelectedPlan(plan.id)}
              data-testid={`plan-card-${plan.id}`}
            >
              {plan.id === 'pro' && (
                <div className="recommended-badge">Recommandé</div>
              )}
              
              <div className="plan-header">
                {getPlanIcon(plan.id)}
                <h2>{plan.name}</h2>
                <p className="plan-description">{plan.description}</p>
              </div>

              <div className="plan-price">
                {plan.price === 0 ? (
                  <>
                    <span className="price">Gratuit</span>
                    <span className="period">{plan.duration_days} jours</span>
                  </>
                ) : (
                  <>
                    <span className="price">{plan.price}€</span>
                    <span className="period">
                      /{plan.duration_days === 365 ? 'an' : 'mois'}
                    </span>
                  </>
                )}
              </div>

              <ul className="plan-features">
                {plan.features.map((feature, idx) => (
                  <li key={idx}>
                    <Check size={16} className="check-icon" />
                    {feature}
                  </li>
                ))}
              </ul>

              <button
                className={`subscribe-btn ${plan.id === 'pro' ? 'primary' : ''}`}
                onClick={(e) => {
                  e.stopPropagation();
                  handleSubscribe(plan.id);
                }}
                disabled={processingPlan === plan.id}
                data-testid={`subscribe-btn-${plan.id}`}
              >
                {processingPlan === plan.id ? (
                  <>
                    <Loader2 className="btn-spinner" />
                    Chargement...
                  </>
                ) : (
                  <>
                    <CreditCard size={18} />
                    {plan.is_trial ? 'Commencer l\'essai' : 'Souscrire'}
                  </>
                )}
              </button>

              {plan.requires_card && (
                <p className="card-notice">
                  <CreditCard size={14} />
                  Carte bancaire requise
                </p>
              )}
            </div>
          ))}
        </div>

        {/* Credit Packages Section */}
        {creditPackages.length > 0 && (
          <div className="credits-section">
            <h2>Packs de Crédits</h2>
            <p className="credits-subtitle">
              Utilisez les crédits pour les fonctionnalités premium
            </p>
            
            <div className="credits-grid" data-testid="credits-grid">
              {creditPackages.map((pkg) => (
                <div 
                  key={pkg.id}
                  className="credit-card"
                  data-testid={`credit-card-${pkg.id}`}
                >
                  <h3>{pkg.name}</h3>
                  <div className="credit-amount">
                    <span className="credits">{pkg.credits}</span>
                    {pkg.bonus > 0 && (
                      <span className="bonus">+{pkg.bonus} bonus</span>
                    )}
                  </div>
                  <div className="credit-price">{pkg.price}€</div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Footer */}
        <div className="pricing-footer">
          <p>
            Tous les paiements sont sécurisés par <strong>Stripe</strong>.
            <br />
            Questions ? Contactez-nous à <a href="mailto:support@labelos.io">support@labelos.io</a>
          </p>
        </div>
      </div>
    </div>
  );
};

export default PricingPage;
