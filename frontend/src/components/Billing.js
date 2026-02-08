// Billing Components for LabelOS SaaS
import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import axios from 'axios';
import { useAuth } from './Auth';
import { 
  CreditCard, Check, AlertTriangle, Zap, Shield, 
  Users, Headphones, ArrowRight, RefreshCw, Crown
} from 'lucide-react';

const API = process.env.REACT_APP_BACKEND_URL;

// ============== SUBSCRIPTION PLANS ==============
const PLAN_FEATURES = {
  starter: {
    icon: Zap,
    color: '#00E0C6',
    features: ['5 Artists', '10 Projects', 'Basic Support', 'Email Notifications']
  },
  pro: {
    icon: Shield,
    color: '#38bdf8',
    features: ['Unlimited Artists', 'Unlimited Projects', 'Priority Support', 'API Access', 'Advanced Analytics']
  },
  enterprise: {
    icon: Crown,
    color: '#a78bfa',
    features: ['Everything in Pro', 'Custom Integrations', 'Dedicated Support', 'SLA', 'Custom Branding']
  }
};

// ============== BILLING PAGE ==============
export const BillingPage = () => {
  const [plans, setPlans] = useState({});
  const [subscription, setSubscription] = useState(null);
  const [loading, setLoading] = useState(true);
  const [checkoutLoading, setCheckoutLoading] = useState(null);
  const { user, refreshUser } = useAuth();
  const navigate = useNavigate();

  const fetchData = useCallback(async () => {
    try {
      const [plansRes, subRes] = await Promise.all([
        axios.get(`${API}/api/billing/plans`),
        axios.get(`${API}/api/billing/subscription`)
      ]);
      setPlans(plansRes.data);
      setSubscription(subRes.data);
    } catch (err) {
      console.error('Failed to fetch billing data:', err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const handleSubscribe = async (planId) => {
    setCheckoutLoading(planId);
    try {
      const res = await axios.post(`${API}/api/billing/checkout`, {
        plan_id: planId,
        origin_url: window.location.origin
      });
      window.location.href = res.data.checkout_url;
    } catch (err) {
      console.error('Checkout failed:', err);
      alert('Failed to start checkout. Please try again.');
    } finally {
      setCheckoutLoading(null);
    }
  };

  if (loading) {
    return (
      <div className="loading-container">
        <div className="cyber-loader"></div>
        <span>Loading billing...</span>
      </div>
    );
  }

  const isActive = subscription?.status === 'active';
  const isTrialing = subscription?.status === 'trialing';

  return (
    <div className="billing-page" data-testid="billing-page">
      <div className="page-title">
        <h1><CreditCard size={24} /> Billing & Subscription</h1>
      </div>

      {/* Current Status */}
      <div className="cyber-card billing-status">
        <div className="status-header">
          <h3>Current Plan</h3>
          <span className={`plan-badge ${subscription?.status}`}>
            {isActive ? 'Active' : isTrialing ? 'Trial' : 'Inactive'}
          </span>
        </div>
        <div className="status-info">
          <p>
            {isActive && `You're on the ${subscription?.plan || 'Starter'} plan.`}
            {isTrialing && `Trial ends: ${new Date(subscription?.trial_ends_at).toLocaleDateString()}`}
            {!isActive && !isTrialing && 'Upgrade to unlock all features.'}
          </p>
        </div>
      </div>

      {/* Plans Grid */}
      <div className="plans-grid">
        {Object.entries(plans).map(([planId, plan]) => {
          const planConfig = PLAN_FEATURES[planId] || PLAN_FEATURES.starter;
          const Icon = planConfig.icon;
          const isCurrentPlan = subscription?.plan === planId && isActive;

          return (
            <div 
              key={planId} 
              className={`plan-card ${isCurrentPlan ? 'current' : ''}`}
              data-testid={`plan-${planId}`}
            >
              <div className="plan-header" style={{ borderColor: planConfig.color }}>
                <div className="plan-icon" style={{ background: `${planConfig.color}20`, color: planConfig.color }}>
                  <Icon size={28} />
                </div>
                <h3>{plan.name}</h3>
                <div className="plan-price">
                  <span className="price">${plan.price}</span>
                  <span className="period">/month</span>
                </div>
              </div>
              
              <ul className="plan-features">
                {(planConfig.features || plan.features).map((feature, i) => (
                  <li key={i}>
                    <Check size={16} style={{ color: planConfig.color }} />
                    <span>{feature}</span>
                  </li>
                ))}
              </ul>

              <button
                className={`plan-btn ${isCurrentPlan ? 'current' : ''}`}
                onClick={() => !isCurrentPlan && handleSubscribe(planId)}
                disabled={isCurrentPlan || checkoutLoading === planId}
                style={{ 
                  background: isCurrentPlan ? 'transparent' : planConfig.color,
                  borderColor: planConfig.color
                }}
              >
                {checkoutLoading === planId ? (
                  <><RefreshCw size={16} className="spin" /> Processing...</>
                ) : isCurrentPlan ? (
                  'Current Plan'
                ) : (
                  <>Subscribe <ArrowRight size={16} /></>
                )}
              </button>
            </div>
          );
        })}
      </div>
    </div>
  );
};

// ============== BILLING SUCCESS PAGE ==============
export const BillingSuccessPage = () => {
  const [status, setStatus] = useState('checking');
  const [attempts, setAttempts] = useState(0);
  const location = useLocation();
  const navigate = useNavigate();
  const { refreshUser } = useAuth();

  useEffect(() => {
    const params = new URLSearchParams(location.search);
    const sessionId = params.get('session_id');

    if (!sessionId) {
      navigate('/billing');
      return;
    }

    const checkStatus = async () => {
      try {
        const res = await axios.get(`${API}/api/billing/checkout/status/${sessionId}`);
        
        if (res.data.payment_status === 'paid') {
          setStatus('success');
          await refreshUser();
        } else if (res.data.status === 'expired') {
          setStatus('expired');
        } else if (attempts < 5) {
          setTimeout(() => setAttempts(a => a + 1), 2000);
        } else {
          setStatus('pending');
        }
      } catch (err) {
        console.error('Status check failed:', err);
        setStatus('error');
      }
    };

    checkStatus();
  }, [location, navigate, attempts, refreshUser]);

  return (
    <div className="billing-success-page" data-testid="billing-success">
      <div className="cyber-card success-card">
        {status === 'checking' && (
          <>
            <div className="cyber-loader"></div>
            <h2>Processing Payment...</h2>
            <p>Please wait while we confirm your subscription.</p>
          </>
        )}
        
        {status === 'success' && (
          <>
            <div className="success-icon">
              <Check size={48} />
            </div>
            <h2>Payment Successful!</h2>
            <p>Your subscription is now active. Enjoy LabelOS!</p>
            <button className="cyber-btn primary" onClick={() => navigate('/')}>
              Go to Dashboard
            </button>
          </>
        )}

        {status === 'expired' && (
          <>
            <div className="error-icon">
              <AlertTriangle size={48} />
            </div>
            <h2>Session Expired</h2>
            <p>Your checkout session has expired. Please try again.</p>
            <button className="cyber-btn primary" onClick={() => navigate('/billing')}>
              Return to Billing
            </button>
          </>
        )}

        {status === 'error' && (
          <>
            <div className="error-icon">
              <AlertTriangle size={48} />
            </div>
            <h2>Something Went Wrong</h2>
            <p>We couldn't verify your payment. Please contact support.</p>
            <button className="cyber-btn primary" onClick={() => navigate('/billing')}>
              Return to Billing
            </button>
          </>
        )}
      </div>
    </div>
  );
};

// ============== PAYWALL OVERLAY ==============
export const PaywallOverlay = ({ onClose }) => {
  const navigate = useNavigate();

  return (
    <div className="paywall-overlay" data-testid="paywall-overlay">
      <div className="paywall-content">
        <div className="paywall-icon">
          <AlertTriangle size={48} />
        </div>
        <h2>Upgrade Required</h2>
        <p>Your trial has ended or subscription is inactive.</p>
        <p>Upgrade to continue using LabelOS.</p>
        <div className="paywall-actions">
          <button className="cyber-btn primary" onClick={() => navigate('/billing')}>
            View Plans
          </button>
          {onClose && (
            <button className="cyber-btn secondary" onClick={onClose}>
              Continue in Read-Only
            </button>
          )}
        </div>
      </div>
    </div>
  );
};

// ============== SUBSCRIPTION CHECK HOOK ==============
export const useSubscription = () => {
  const { user } = useAuth();
  
  const isActive = user?.subscription_status === 'active' || user?.subscription_status === 'trialing';
  const canWrite = isActive;
  const showPaywall = user && !isActive;

  return { isActive, canWrite, showPaywall };
};

export default { BillingPage, BillingSuccessPage, PaywallOverlay, useSubscription };
