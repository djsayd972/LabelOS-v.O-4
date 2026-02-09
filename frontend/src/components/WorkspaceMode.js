// Workspace Mode Hook for LabelOS
// Provides workspace mode context for conditional UI rendering
// Internal workspaces: hide billing/trial/limits UI
// Commercial workspaces: show SaaS UI normally

import { useState, useEffect, useCallback, createContext, useContext } from 'react';
import { useAuth } from './Auth';

const API_URL = process.env.REACT_APP_BACKEND_URL;

// Context
const WorkspaceModeContext = createContext(null);

// Provider component
export const WorkspaceModeProvider = ({ children }) => {
  const { token, user, isAuthenticated } = useAuth();
  const [modeConfig, setModeConfig] = useState(null);
  const [uiConfig, setUiConfig] = useState(null);
  const [limits, setLimits] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const workspaceId = user?.tenant_id;

  const fetchWorkspaceMode = useCallback(async () => {
    if (!workspaceId || !token) {
      setLoading(false);
      return;
    }

    try {
      // Fetch mode config
      const modeRes = await fetch(`${API_URL}/api/workspaces/${workspaceId}/mode`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      
      if (modeRes.ok) {
        const modeData = await modeRes.json();
        setModeConfig(modeData);
      }

      // Fetch UI config
      const uiRes = await fetch(`${API_URL}/api/workspaces/${workspaceId}/mode/ui-config`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      
      if (uiRes.ok) {
        const uiData = await uiRes.json();
        setUiConfig(uiData);
      }

      // Fetch limits
      const limitsRes = await fetch(`${API_URL}/api/workspaces/${workspaceId}/mode/limits`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      
      if (limitsRes.ok) {
        const limitsData = await limitsRes.json();
        setLimits(limitsData);
      }

      setError(null);
    } catch (err) {
      console.error('Failed to fetch workspace mode:', err);
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [workspaceId, token]);

  useEffect(() => {
    if (isAuthenticated) {
      fetchWorkspaceMode();
    } else {
      setLoading(false);
    }
  }, [isAuthenticated, fetchWorkspaceMode]);

  // Derived values for easy access
  const isInternal = modeConfig?.workspace_mode === 'internal';
  const isCommercial = modeConfig?.workspace_mode === 'commercial';
  const hasUnlimitedAccess = uiConfig?.has_unlimited_access || false;

  // UI visibility helpers
  const shouldShowTrialBanner = uiConfig?.show_trial_banner || false;
  const shouldShowUpgradePrompts = uiConfig?.show_upgrade_prompts || false;
  const shouldShowBillingUI = uiConfig?.show_billing_ui || false;
  const shouldShowLimitsWarnings = uiConfig?.show_limits_warnings || false;
  const shouldShowStripeElements = uiConfig?.show_stripe_elements || false;

  const value = {
    // Raw data
    modeConfig,
    uiConfig,
    limits,
    loading,
    error,
    
    // Mode checks
    isInternal,
    isCommercial,
    hasUnlimitedAccess,
    workspaceMode: modeConfig?.workspace_mode || 'commercial',
    
    // UI visibility
    shouldShowTrialBanner,
    shouldShowUpgradePrompts,
    shouldShowBillingUI,
    shouldShowLimitsWarnings,
    shouldShowStripeElements,
    
    // Subscription status
    isSubscriptionActive: uiConfig?.subscription_active || false,
    
    // Limits
    isUnlimited: limits?.unlimited || false,
    featureLimits: limits?.limits,
    currentUsage: limits?.usage,
    
    // Actions
    refresh: fetchWorkspaceMode,
  };

  return (
    <WorkspaceModeContext.Provider value={value}>
      {children}
    </WorkspaceModeContext.Provider>
  );
};

// Hook
export const useWorkspaceMode = () => {
  const context = useContext(WorkspaceModeContext);
  if (!context) {
    // Return default values if provider not found (for backward compatibility)
    return {
      isInternal: false,
      isCommercial: true,
      hasUnlimitedAccess: false,
      shouldShowTrialBanner: true,
      shouldShowUpgradePrompts: true,
      shouldShowBillingUI: true,
      shouldShowLimitsWarnings: true,
      shouldShowStripeElements: true,
      isSubscriptionActive: false,
      isUnlimited: false,
      loading: false,
    };
  }
  return context;
};

// Conditional render component
export const ShowIfCommercial = ({ children }) => {
  const { isCommercial, loading } = useWorkspaceMode();
  
  if (loading) return null;
  if (!isCommercial) return null;
  
  return children;
};

export const ShowIfInternal = ({ children }) => {
  const { isInternal, loading } = useWorkspaceMode();
  
  if (loading) return null;
  if (!isInternal) return null;
  
  return children;
};

export const HideIfInternal = ({ children }) => {
  const { isInternal, loading } = useWorkspaceMode();
  
  if (loading) return null;
  if (isInternal) return null;
  
  return children;
};

// Trial banner component (only shows for commercial workspaces)
export const TrialBanner = ({ daysLeft, onUpgrade }) => {
  const { shouldShowTrialBanner, isInternal } = useWorkspaceMode();
  
  if (isInternal || !shouldShowTrialBanner) return null;
  
  return (
    <div className="trial-banner" data-testid="trial-banner">
      <span>
        {daysLeft > 0 
          ? `Trial ends in ${daysLeft} days` 
          : 'Trial expired'}
      </span>
      <button onClick={onUpgrade}>Upgrade Now</button>
    </div>
  );
};

// Upgrade prompt (only shows for commercial)
export const UpgradePrompt = ({ feature, children }) => {
  const { shouldShowUpgradePrompts, isInternal } = useWorkspaceMode();
  
  if (isInternal || !shouldShowUpgradePrompts) return null;
  
  return (
    <div className="upgrade-prompt" data-testid="upgrade-prompt">
      {children || `Upgrade to unlock ${feature}`}
    </div>
  );
};

// Limits warning (only for commercial)
export const LimitsWarning = ({ resource, current, max }) => {
  const { shouldShowLimitsWarnings, isUnlimited } = useWorkspaceMode();
  
  if (isUnlimited || !shouldShowLimitsWarnings) return null;
  
  const percentage = (current / max) * 100;
  if (percentage < 80) return null;
  
  return (
    <div className={`limits-warning ${percentage >= 100 ? 'at-limit' : ''}`} data-testid="limits-warning">
      {percentage >= 100 
        ? `${resource} limit reached (${current}/${max})`
        : `Approaching ${resource} limit (${current}/${max})`}
    </div>
  );
};

export default useWorkspaceMode;
