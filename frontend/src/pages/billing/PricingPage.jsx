/**
 * LabelOS Pricing Tunnel v2 — Intelligent Purchase Flow
 * Optimized for conversion with clear UX
 */
import React, { useState, useEffect, useMemo } from 'react';
import { useNavigate, useSearchParams, Link } from 'react-router-dom';
import { useAuth } from '@/components/Auth';
import { 
  Check, X, CreditCard, Zap, Building2, Crown, ArrowLeft, 
  AlertCircle, Loader2, Shield, Sparkles, ArrowRight,
  Users, HardDrive, HeadphonesIcon, Code, Download, Clock,
  ChevronRight, Star, Lock, RefreshCw
} from 'lucide-react';
import './PricingTunnel.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

// Step indicators
const STEPS = [
  { id: 1, label: 'Choisir', icon: Zap },
  { id: 2, label: 'Payer', icon: CreditCard },
  { id: 3, label: 'Activer', icon: Check }
];

// Feature comparison matrix
const FEATURE_MATRIX = [
  { 
    category: 'Équipe',
    features: [
      { name: 'Utilisateurs', trial: '3', starter: '5', pro: '20', enterprise: 'Illimité' },
      { name: 'Rôles personnalisés', trial: false, starter: false, pro: true, enterprise: true },
    ]
  },
  { 
    category: 'Catalogue',
    features: [
      { name: 'Artistes', trial: '5', starter: '25', pro: '100', enterprise: 'Illimité' },
      { name: 'Projets', trial: '10', starter: '50', pro: '200', enterprise: 'Illimité' },
      { name: 'Documents', trial: '50', starter: '500', pro: '5000', enterprise: 'Illimité' },
    ]
  },
  { 
    category: 'Fonctionnalités',
    features: [
      { name: 'Export LCX', trial: false, starter: true, pro: true, enterprise: true },
      { name: 'API Access', trial: false, starter: false, pro: true, enterprise: true },
      { name: 'Analytics avancés', trial: false, starter: false, pro: true, enterprise: true },
      { name: 'Intelligence Executive', trial: false, starter: true, pro: true, enterprise: true },
      { name: 'Centre IA', trial: true, starter: true, pro: true, enterprise: true },
    ]
  },
  { 
    category: 'Support',
    features: [
      { name: 'Support Email', trial: true, starter: true, pro: true, enterprise: true },
      { name: 'Support Prioritaire', trial: false, starter: false, pro: true, enterprise: true },
      { name: 'Account Manager dédié', trial: false, starter: false, pro: false, enterprise: true },
      { name: 'SLA garanti', trial: false, starter: false, pro: false, enterprise: true },
    ]
  }
];

// Plan configurations
const PLAN_CONFIG = {
  trial: {
    icon: Zap,
    color: '#a855f7',
    gradient: 'linear-gradient(135deg, rgba(168, 85, 247, 0.15), rgba(168, 85, 247, 0.05))',
    popular: false
  },
  starter: {
    icon: Building2,
    color: '#00E0C6',
    gradient: 'linear-gradient(135deg, rgba(0, 224, 198, 0.15), rgba(0, 224, 198, 0.05))',
    popular: false
  },
  pro: {
    icon: Crown,
    color: '#f59e0b',
    gradient: 'linear-gradient(135deg, rgba(245, 158, 11, 0.15), rgba(245, 158, 11, 0.05))',
    popular: true
  },
  enterprise: {
    icon: Sparkles,
    color: '#6366f1',
    gradient: 'linear-gradient(135deg, rgba(99, 102, 241, 0.15), rgba(99, 102, 241, 0.05))',
    popular: false
  }
};

export const PricingPage = () => {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const { user, token } = useAuth();
  
  const [plans, setPlans] = useState([]);
  const [loading, setLoading] = useState(true);
  const [processingPlan, setProcessingPlan] = useState(null);
  const [error, setError] = useState(null);
  const [billingCycle, setBillingCycle] = useState('monthly'); // monthly | annual
  const [showComparison, setShowComparison] = useState(false);
  const [currentStep, setCurrentStep] = useState(1);
  
  const sessionId = searchParams.get('session_id');

  useEffect(() => {
    fetchPlans();
  }, []);

  useEffect(() => {
    if (sessionId && token) {
      setCurrentStep(2);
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
    
    try {
      let attempts = 0;
      const maxAttempts = 10;
      
      const poll = async () => {
        attempts++;
        const res = await fetch(`${API_URL}/api/billing/checkout/status/${sid}`, {
          headers: { 'Authorization': `Bearer ${token}` }
        });
        const data = await res.json();
        
        if (data.payment_status === 'paid') {
          setCurrentStep(3);
          setTimeout(() => navigate('/create-workspace'), 2000);
          return;
        } else if (data.status === 'expired' || attempts >= maxAttempts) {
          setError('Session de paiement expirée. Veuillez réessayer.');
          setCurrentStep(1);
          return;
        }
        
        setTimeout(poll, 2000);
      };
      
      await poll();
    } catch (err) {
      setError('Erreur lors de la vérification du paiement');
      setCurrentStep(1);
    }
  };

  const handleSubscribe = async (planId) => {
    if (!token) {
      navigate('/register?redirect=/pricing');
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
          billing_cycle: billingCycle,
          origin_url: window.location.origin
        })
      });

      if (!res.ok) {
        const errData = await res.json();
        throw new Error(errData.detail || 'Erreur lors de la création du checkout');
      }

      const data = await res.json();
      setCurrentStep(2);
      window.location.href = data.checkout_url;
    } catch (err) {
      setError(err.message);
      setProcessingPlan(null);
    }
  };

  const formatPrice = (price, interval) => {
    if (price === 0) return { main: 'Gratuit', sub: '14 jours' };
    
    const monthlyPrice = interval === 'year' ? Math.round(price / 12) : price;
    return {
      main: `${monthlyPrice}€`,
      sub: '/mois',
      annual: interval === 'year' ? `${price}€/an` : null,
      savings: interval === 'year' ? 'Économisez 2 mois' : null
    };
  };

  // Loading State with step progress
  if (loading) {
    return (
      <div className="pricing-tunnel" data-testid="pricing-loading">
        <div className="pricing-tunnel__loading">
          <Loader2 className="pricing-tunnel__spinner" />
          <p>Chargement des plans...</p>
        </div>
      </div>
    );
  }

  // Payment processing state
  if (currentStep === 2) {
    return (
      <div className="pricing-tunnel" data-testid="pricing-processing">
        <div className="pricing-tunnel__processing">
          <div className="pricing-tunnel__processing-card">
            <CreditCard size={48} className="pricing-tunnel__processing-icon" />
            <h2>Traitement du paiement</h2>
            <p>Vous allez être redirigé vers Stripe...</p>
            <div className="pricing-tunnel__processing-bar">
              <div className="pricing-tunnel__processing-progress" />
            </div>
          </div>
        </div>
      </div>
    );
  }

  // Success state
  if (currentStep === 3) {
    return (
      <div className="pricing-tunnel" data-testid="pricing-success">
        <div className="pricing-tunnel__success">
          <div className="pricing-tunnel__success-card">
            <div className="pricing-tunnel__success-icon">
              <Check size={48} />
            </div>
            <h2>Paiement réussi !</h2>
            <p>Votre abonnement est maintenant actif.</p>
            <p className="pricing-tunnel__success-redirect">
              Redirection vers la création de workspace...
            </p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="pricing-tunnel" data-testid="pricing-page">
      {/* Step Progress */}
      <div className="pricing-tunnel__steps">
        {STEPS.map((step, idx) => {
          const Icon = step.icon;
          const isActive = step.id === currentStep;
          const isCompleted = step.id < currentStep;
          
          return (
            <React.Fragment key={step.id}>
              <div className={`step ${isActive ? 'step--active' : ''} ${isCompleted ? 'step--completed' : ''}`}>
                <div className="step__icon">
                  {isCompleted ? <Check size={18} /> : <Icon size={18} />}
                </div>
                <span className="step__label">{step.label}</span>
              </div>
              {idx < STEPS.length - 1 && <div className="step__connector" />}
            </React.Fragment>
          );
        })}
      </div>

      <div className="pricing-tunnel__container">
        {/* Header */}
        <header className="pricing-tunnel__header">
          <Link to="/welcome" className="pricing-tunnel__back">
            <ArrowLeft size={18} />
            <span>Retour</span>
          </Link>
          
          <h1 className="pricing-tunnel__title">Choisissez votre plan</h1>
          <p className="pricing-tunnel__subtitle">
            Commencez gratuitement, évoluez selon vos besoins
          </p>

          {/* Billing Toggle */}
          <div className="pricing-tunnel__toggle">
            <button 
              className={`toggle-btn ${billingCycle === 'monthly' ? 'toggle-btn--active' : ''}`}
              onClick={() => setBillingCycle('monthly')}
            >
              Mensuel
            </button>
            <button 
              className={`toggle-btn ${billingCycle === 'annual' ? 'toggle-btn--active' : ''}`}
              onClick={() => setBillingCycle('annual')}
            >
              Annuel
              <span className="toggle-btn__badge">-17%</span>
            </button>
          </div>
        </header>

        {/* Error Alert */}
        {error && (
          <div className="pricing-tunnel__alert" role="alert">
            <AlertCircle size={18} />
            <span>{error}</span>
            <button onClick={() => setError(null)}>×</button>
          </div>
        )}

        {/* Plans Grid */}
        <div className="pricing-tunnel__grid">
          {plans.map((plan) => {
            const config = PLAN_CONFIG[plan.id] || PLAN_CONFIG.starter;
            const Icon = config.icon;
            const price = formatPrice(plan.price, plan.interval);
            const isPopular = config.popular;
            
            return (
              <article 
                key={plan.id}
                className={`plan-card ${isPopular ? 'plan-card--popular' : ''}`}
                style={{ '--plan-color': config.color }}
                data-testid={`plan-${plan.id}`}
              >
                {isPopular && (
                  <div className="plan-card__badge">
                    <Star size={12} />
                    Plus populaire
                  </div>
                )}
                
                <div className="plan-card__header">
                  <div className="plan-card__icon" style={{ background: config.gradient }}>
                    <Icon size={24} />
                  </div>
                  <h2 className="plan-card__name">{plan.name}</h2>
                  <p className="plan-card__desc">{plan.description}</p>
                </div>

                <div className="plan-card__pricing">
                  <span className="plan-card__price">{price.main}</span>
                  <span className="plan-card__period">{price.sub}</span>
                  {price.savings && (
                    <span className="plan-card__savings">{price.savings}</span>
                  )}
                </div>

                <ul className="plan-card__features">
                  {plan.features.slice(0, 5).map((feature, idx) => (
                    <li key={idx}>
                      <Check size={16} />
                      <span>{feature}</span>
                    </li>
                  ))}
                </ul>

                <button
                  className={`plan-card__btn ${isPopular ? 'plan-card__btn--primary' : ''}`}
                  onClick={() => handleSubscribe(plan.id)}
                  disabled={processingPlan === plan.id}
                  data-testid={`subscribe-${plan.id}`}
                >
                  {processingPlan === plan.id ? (
                    <>
                      <Loader2 className="spin" size={18} />
                      <span>Traitement...</span>
                    </>
                  ) : (
                    <>
                      <span>{plan.is_trial ? 'Essai gratuit' : 'Souscrire'}</span>
                      <ArrowRight size={18} />
                    </>
                  )}
                </button>

                {plan.requires_card && !plan.is_trial && (
                  <p className="plan-card__note">
                    <CreditCard size={14} />
                    <span>Carte requise • Annulation à tout moment</span>
                  </p>
                )}
              </article>
            );
          })}
        </div>

        {/* Comparison Toggle */}
        <button 
          className="pricing-tunnel__compare-toggle"
          onClick={() => setShowComparison(!showComparison)}
        >
          {showComparison ? 'Masquer' : 'Voir'} la comparaison détaillée
          <ChevronRight size={18} className={showComparison ? 'rotate-90' : ''} />
        </button>

        {/* Feature Comparison Table */}
        {showComparison && (
          <div className="pricing-tunnel__comparison" data-testid="comparison-table">
            <table className="comparison-table">
              <thead>
                <tr>
                  <th>Fonctionnalités</th>
                  <th>Essai</th>
                  <th>Starter</th>
                  <th className="highlight">Pro</th>
                  <th>Enterprise</th>
                </tr>
              </thead>
              <tbody>
                {FEATURE_MATRIX.map((category) => (
                  <React.Fragment key={category.category}>
                    <tr className="category-row">
                      <td colSpan={5}>{category.category}</td>
                    </tr>
                    {category.features.map((feature) => (
                      <tr key={feature.name}>
                        <td className="feature-name">{feature.name}</td>
                        <td>{renderFeatureValue(feature.trial)}</td>
                        <td>{renderFeatureValue(feature.starter)}</td>
                        <td className="highlight">{renderFeatureValue(feature.pro)}</td>
                        <td>{renderFeatureValue(feature.enterprise)}</td>
                      </tr>
                    ))}
                  </React.Fragment>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Trust Section */}
        <div className="pricing-tunnel__trust">
          <div className="trust-item">
            <Shield size={24} />
            <div>
              <strong>Paiement sécurisé</strong>
              <span>Cryptage SSL via Stripe</span>
            </div>
          </div>
          <div className="trust-item">
            <RefreshCw size={24} />
            <div>
              <strong>Annulation facile</strong>
              <span>Sans engagement, sans frais</span>
            </div>
          </div>
          <div className="trust-item">
            <Download size={24} />
            <div>
              <strong>Export garanti</strong>
              <span>Vos données vous appartiennent</span>
            </div>
          </div>
          <div className="trust-item">
            <Lock size={24} />
            <div>
              <strong>RGPD compliant</strong>
              <span>Hébergement EU</span>
            </div>
          </div>
        </div>

        {/* FAQ Quick */}
        <div className="pricing-tunnel__faq">
          <h3>Questions fréquentes</h3>
          <div className="faq-grid">
            <div className="faq-item">
              <strong>Puis-je changer de plan ?</strong>
              <p>Oui, à tout moment. La différence est calculée au prorata.</p>
            </div>
            <div className="faq-item">
              <strong>Comment annuler ?</strong>
              <p>Depuis votre espace Facturation en 2 clics. Pas de questions posées.</p>
            </div>
            <div className="faq-item">
              <strong>L'essai est-il vraiment gratuit ?</strong>
              <p>Oui, 14 jours complets. Aucune carte requise pour commencer.</p>
            </div>
            <div className="faq-item">
              <strong>Mes données sont-elles sécurisées ?</strong>
              <p>Cryptage AES-256, backups quotidiens, hébergement en Europe.</p>
            </div>
          </div>
        </div>

        {/* Footer */}
        <footer className="pricing-tunnel__footer">
          <p>
            Besoin d'aide ? <a href="mailto:support@labelos.io">support@labelos.io</a>
          </p>
        </footer>
      </div>

      {/* Background */}
      <div className="pricing-tunnel__bg" aria-hidden="true" />
    </div>
  );
};

// Helper to render feature values
const renderFeatureValue = (value) => {
  if (value === true) return <Check size={18} className="feature-check" />;
  if (value === false) return <X size={18} className="feature-x" />;
  return <span className="feature-value">{value}</span>;
};

export default PricingPage;
