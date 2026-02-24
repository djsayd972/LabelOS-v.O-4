/* LabelOS - Cockpit Today Widget
 * Deterministic, actionable department assistant
 * NOT a chatbot - computed from real workspace data
 */

import { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../Auth';
import { 
  AlertTriangle, 
  AlertCircle, 
  Info, 
  ChevronRight,
  RefreshCw,
  Sunrise
} from 'lucide-react';
import './CockpitTodayWidget.css';

// Severity badge component
const SeverityBadge = ({ severity }) => {
  const config = {
    critical: { icon: AlertTriangle, className: 'badge-critical' },
    warning: { icon: AlertCircle, className: 'badge-warning' },
    info: { icon: Info, className: 'badge-info' }
  };
  
  const { icon: Icon, className } = config[severity] || config.info;
  
  return (
    <span className={`severity-badge ${className}`}>
      <Icon size={14} />
    </span>
  );
};

// Counter pill component
const CounterPill = ({ label, value, variant = 'default' }) => (
  <div className={`counter-pill ${variant}`} data-testid={`counter-${label.toLowerCase().replace(/\s+/g, '-')}`}>
    <span className="counter-value">{value}</span>
    <span className="counter-label">{label}</span>
  </div>
);

// Main widget component
export const CockpitTodayWidget = ({ roleName = 'Assistant' }) => {
  const navigate = useNavigate();
  const { token } = useAuth();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [refreshing, setRefreshing] = useState(false);

  const API = process.env.REACT_APP_BACKEND_URL;

  const fetchAssistantData = useCallback(async (isRefresh = false) => {
    // Use token from Auth context
    const authToken = token || localStorage.getItem('accessToken');
    
    if (!authToken) {
      setError('Non authentifié');
      setLoading(false);
      return;
    }

    if (isRefresh) setRefreshing(true);
    else setLoading(true);
    
    try {
      const response = await fetch(`${API}/api/cockpits/assistant/today`, {
        headers: {
          'Authorization': `Bearer ${authToken}`,
          'Content-Type': 'application/json'
        }
      });

      if (!response.ok) {
        const errData = await response.json().catch(() => ({}));
        throw new Error(errData.detail || 'Erreur lors du chargement');
      }

      const result = await response.json();
      setData(result);
      setError(null);
    } catch (err) {
      console.error('Assistant fetch error:', err);
      setError(err.message);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, [API, token]);

  useEffect(() => {
    let isMounted = true;
    let intervalId;
    
    const loadData = async () => {
      if (!token || !isMounted) return;
      
      const authToken = token || localStorage.getItem('accessToken');
      
      if (!authToken) {
        if (isMounted) {
          setError('Non authentifié');
          setLoading(false);
        }
        return;
      }

      setLoading(true);
      
      try {
        const response = await fetch(`${API}/api/cockpits/assistant/today`, {
          headers: {
            'Authorization': `Bearer ${authToken}`,
            'Content-Type': 'application/json'
          }
        });

        if (!isMounted) return;

        if (!response.ok) {
          const errData = await response.json().catch(() => ({}));
          throw new Error(errData.detail || 'Erreur lors du chargement');
        }

        const result = await response.json();
        if (isMounted) {
          setData(result);
          setError(null);
        }
      } catch (err) {
        console.error('Assistant fetch error:', err);
        if (isMounted) {
          setError(err.message);
        }
      } finally {
        if (isMounted) {
          setLoading(false);
          setRefreshing(false);
        }
      }
    };
    
    loadData();
    
    // Refresh every 5 minutes
    intervalId = setInterval(() => {
      if (token && isMounted) {
        setRefreshing(true);
        loadData();
      }
    }, 5 * 60 * 1000);
    
    return () => {
      isMounted = false;
      if (intervalId) clearInterval(intervalId);
    };
  }, [API, token]);

  const handleCTA = (href) => {
    if (href.startsWith('http')) {
      window.open(href, '_blank');
    } else {
      navigate(href);
    }
  };

  // Role-specific assistant names
  const getAssistantTitle = (role) => {
    const titles = {
      'SYSTEM_ADMIN': 'Assistant Admin',
      'LABEL_ADMIN': 'Assistant Label',
      'OPS_MANAGER': 'Assistant Ops',
      'CREATIVE_USER': 'Assistant Créatif',
      'ARTIST_USER': 'Assistant Artiste',
      'FINANCE_RESTRICT': 'Assistant Finance',
      'PARTNER_VIEW': 'Assistant Partenaire'
    };
    return titles[role] || 'Assistant';
  };

  // Get primary counters for role
  const getPrimaryCounters = (role, counters) => {
    if (!counters) return [];
    
    const counterConfigs = {
      'SYSTEM_ADMIN': [
        { key: 'pending_approvals', label: 'En attente', variant: counters.pending_approvals > 0 ? 'warning' : 'default' },
        { key: 'active_members', label: 'Membres actifs', variant: 'default' },
        { key: 'active_sessions', label: 'Sessions', variant: 'default' }
      ],
      'LABEL_ADMIN': [
        { key: 'releases_pending_qc', label: 'Releases QC', variant: counters.releases_pending_qc > 0 ? 'warning' : 'default' },
        { key: 'releases_ready', label: 'Prêtes', variant: counters.releases_ready > 0 ? 'success' : 'default' },
        { key: 'pending_approvals', label: 'Approbations', variant: counters.pending_approvals > 0 ? 'warning' : 'default' }
      ],
      'OPS_MANAGER': [
        { key: 'overdue_tasks', label: 'En retard', variant: counters.overdue_tasks > 0 ? 'critical' : 'default' },
        { key: 'my_tasks', label: 'Mes tâches', variant: 'default' },
        { key: 'today_events', label: 'Aujourd\'hui', variant: 'default' }
      ],
      'CREATIVE_USER': [
        { key: 'tasks_due_soon', label: 'Cette semaine', variant: counters.tasks_due_soon > 3 ? 'warning' : 'default' },
        { key: 'overdue_tasks', label: 'En retard', variant: counters.overdue_tasks > 0 ? 'critical' : 'default' },
        { key: 'accessible_documents', label: 'Documents', variant: 'default' }
      ],
      'ARTIST_USER': [
        { key: 'my_releases', label: 'Mes releases', variant: 'default' },
        { key: 'my_tasks', label: 'Mes tâches', variant: 'default' },
        { key: 'qc_failures', label: 'QC à corriger', variant: counters.qc_failures > 0 ? 'warning' : 'default' }
      ],
      'FINANCE_RESTRICT': [
        { key: 'my_tasks', label: 'Mes tâches', variant: 'default' },
        { key: 'finance_tasks', label: 'Finance', variant: counters.finance_tasks > 0 ? 'warning' : 'default' },
        { key: 'legal_documents', label: 'Documents', variant: 'default' }
      ],
      'PARTNER_VIEW': [
        { key: 'shared_documents', label: 'Documents', variant: 'default' },
        { key: 'visible_projects', label: 'Projets', variant: 'default' }
      ]
    };

    const config = counterConfigs[role] || [];
    return config.filter(c => counters[c.key] !== undefined);
  };

  // Loading state
  if (loading) {
    return (
      <div className="cockpit-today-widget loading" data-testid="cockpit-today-widget">
        <div className="widget-header">
          <div className="header-left">
            <Sunrise size={20} className="sunrise-icon" />
            <h3>Aujourd'hui</h3>
          </div>
        </div>
        <div className="widget-loading">
          <RefreshCw size={20} className="spin" />
          <span>Chargement...</span>
        </div>
      </div>
    );
  }

  // Error state
  if (error) {
    return (
      <div className="cockpit-today-widget error" data-testid="cockpit-today-widget">
        <div className="widget-header">
          <div className="header-left">
            <Sunrise size={20} className="sunrise-icon" />
            <h3>Aujourd'hui</h3>
          </div>
        </div>
        <div className="widget-error">
          <AlertCircle size={18} />
          <span>{error}</span>
          <button onClick={() => fetchAssistantData()} className="retry-btn">
            Réessayer
          </button>
        </div>
      </div>
    );
  }

  if (!data) return null;

  const role = data.role;
  const assistantTitle = getAssistantTitle(role);
  const primaryCounters = getPrimaryCounters(role, data.counters);

  return (
    <div className="cockpit-today-widget" data-testid="cockpit-today-widget">
      {/* Header */}
      <div className="widget-header">
        <div className="header-left">
          <Sunrise size={20} className="sunrise-icon" />
          <h3>Aujourd'hui</h3>
          <span className="assistant-name">{assistantTitle}</span>
        </div>
        <div className="header-right">
          <button 
            className={`refresh-btn ${refreshing ? 'refreshing' : ''}`}
            onClick={() => fetchAssistantData(true)}
            disabled={refreshing}
            title="Actualiser"
          >
            <RefreshCw size={16} className={refreshing ? 'spin' : ''} />
          </button>
        </div>
      </div>

      {/* Counters Row */}
      {primaryCounters.length > 0 && (
        <div className="counters-row" data-testid="counters-row">
          {primaryCounters.map(({ key, label, variant }) => (
            <CounterPill 
              key={key} 
              label={label} 
              value={data.counters[key] || 0}
              variant={variant}
            />
          ))}
        </div>
      )}

      {/* Messages */}
      <div className="messages-list" data-testid="messages-list">
        {data.messages.map((msg, idx) => (
          <div 
            key={msg.id || idx} 
            className={`message-item severity-${msg.severity}`}
            data-testid={`message-${msg.id}`}
          >
            <SeverityBadge severity={msg.severity} />
            <span className="message-text">{msg.text}</span>
            {msg.cta && (
              <button 
                className="cta-btn"
                onClick={() => handleCTA(msg.cta.href)}
                data-testid={`cta-${msg.id}`}
              >
                {msg.cta.label}
                <ChevronRight size={14} />
              </button>
            )}
          </div>
        ))}
      </div>

      {/* Footer */}
      <div className="widget-footer">
        <span className="workspace-name">{data.workspace_name}</span>
        {data.department && (
          <span className="department-badge">{data.department}</span>
        )}
      </div>
    </div>
  );
};

export default CockpitTodayWidget;
