/* LabelOS - Cockpit Assistant Widget V2
 * Complete AI-like assistant with Missions, Risks, Quick Actions
 * Deterministic, rule-based system
 */

import { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../Auth';
import { 
  Target, AlertTriangle, Zap, RefreshCw, ChevronRight,
  CheckCircle2, Clock, AlertCircle, Info, 
  Shield, Crown, Settings, Palette, Music, DollarSign, Handshake,
  ArrowRight, Bell, Calendar, Users, FileText, Folder, CheckSquare,
  Plus, Radio, Mic, GitBranch, Mail, FileSearch, UserPlus
} from 'lucide-react';
import './CockpitAssistantV2.css';

// Icon mapping
const ICONS = {
  Shield, Crown, Settings, Palette, Music, DollarSign, Handshake,
  Target, AlertTriangle, Zap, CheckCircle2, Clock, AlertCircle, Info,
  Bell, Calendar, Users, FileText, Folder, CheckSquare, Plus, Radio,
  Mic, GitBranch, Mail, FileSearch, UserPlus, ChevronRight, ArrowRight
};

const getIcon = (name, size = 18) => {
  const Icon = ICONS[name] || Info;
  return <Icon size={size} />;
};

// Severity badge
const SeverityIndicator = ({ severity }) => {
  const config = {
    critical: { icon: AlertTriangle, className: 'severity-critical', label: 'Critique' },
    warning: { icon: AlertCircle, className: 'severity-warning', label: 'Attention' },
    info: { icon: Info, className: 'severity-info', label: 'Info' },
    success: { icon: CheckCircle2, className: 'severity-success', label: 'OK' }
  };
  const { icon: Icon, className } = config[severity] || config.info;
  return (
    <span className={`severity-indicator ${className}`}>
      <Icon size={14} />
    </span>
  );
};

// Priority badge for missions
const PriorityBadge = ({ priority }) => {
  const colors = {
    'P0': 'priority-p0',
    'P1': 'priority-p1', 
    'P2': 'priority-p2'
  };
  return <span className={`priority-badge ${colors[priority] || 'priority-p2'}`}>{priority}</span>;
};

// Status badge for missions
const StatusBadge = ({ status }) => {
  const config = {
    'pending': { label: 'À faire', className: 'status-pending' },
    'in_progress': { label: 'En cours', className: 'status-progress' },
    'completed': { label: 'Terminé', className: 'status-completed' },
    'blocked': { label: 'Bloqué', className: 'status-blocked' }
  };
  const { label, className } = config[status] || config.pending;
  return <span className={`status-badge ${className}`}>{label}</span>;
};

// Mission card component
const MissionCard = ({ mission, onClick }) => (
  <div 
    className={`mission-card priority-${mission.priority?.toLowerCase()}`}
    onClick={() => mission.cta_href && onClick(mission.cta_href)}
    data-testid={`mission-${mission.id}`}
  >
    <div className="mission-header">
      <PriorityBadge priority={mission.priority} />
      <StatusBadge status={mission.status} />
    </div>
    <h4 className="mission-title">{mission.title}</h4>
    <p className="mission-description">{mission.description}</p>
    {mission.cta_label && (
      <button className="mission-cta">
        {mission.cta_label}
        <ChevronRight size={14} />
      </button>
    )}
  </div>
);

// Risk alert component
const RiskAlert = ({ risk, onClick }) => (
  <div 
    className={`risk-alert severity-${risk.severity}`}
    onClick={() => risk.cta_href && onClick(risk.cta_href)}
    data-testid={`risk-${risk.id}`}
  >
    <SeverityIndicator severity={risk.severity} />
    <div className="risk-content">
      <span className="risk-title">{risk.title}</span>
      <span className="risk-description">{risk.description}</span>
    </div>
    {risk.cta_label && (
      <button className="risk-cta">
        {risk.cta_label}
        <ChevronRight size={12} />
      </button>
    )}
  </div>
);

// Quick action button
const QuickActionButton = ({ action, onClick }) => (
  <button 
    className={`quick-action-btn variant-${action.variant || 'default'}`}
    onClick={() => action.href && onClick(action.href)}
    data-testid={`action-${action.id}`}
  >
    {getIcon(action.icon, 18)}
    <span className="action-label">{action.label}</span>
    {action.badge_count > 0 && (
      <span className="action-badge">{action.badge_count}</span>
    )}
  </button>
);

// Counter pill
const CounterPill = ({ label, value, variant = 'default' }) => (
  <div className={`counter-pill-v2 ${variant}`}>
    <span className="counter-value-v2">{value}</span>
    <span className="counter-label-v2">{label}</span>
  </div>
);

// Handoff notification
const HandoffNotification = ({ handoff, onAccept }) => (
  <div className="handoff-notification" data-testid={`handoff-${handoff.id}`}>
    <div className="handoff-header">
      <span className="handoff-from">De: {handoff.from_department}</span>
      <span className="handoff-time">{new Date(handoff.created_at).toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' })}</span>
    </div>
    <div className="handoff-content">
      <strong>{handoff.entity_title}</strong>
      <p>{handoff.message}</p>
    </div>
    <div className="handoff-actions">
      <button className="btn-accept" onClick={() => onAccept(handoff.id)}>
        <CheckCircle2 size={14} /> Accepter
      </button>
    </div>
  </div>
);

// Main Widget Component
export const CockpitAssistantV2 = ({ compact = false }) => {
  const navigate = useNavigate();
  const { token } = useAuth();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [refreshing, setRefreshing] = useState(false);
  const [activeSection, setActiveSection] = useState('missions');

  const API = process.env.REACT_APP_BACKEND_URL;

  const fetchAssistantData = useCallback(async (isRefresh = false) => {
    const authToken = token || localStorage.getItem('accessToken');
    if (!authToken) {
      setError('Non authentifié');
      setLoading(false);
      return;
    }

    if (isRefresh) setRefreshing(true);
    else setLoading(true);

    try {
      const response = await fetch(`${API}/api/cockpits/v2/assistant`, {
        headers: {
          'Authorization': `Bearer ${authToken}`,
          'Content-Type': 'application/json'
        }
      });

      if (!response.ok) {
        const errData = await response.json().catch(() => ({}));
        throw new Error(errData.detail || 'Erreur de chargement');
      }

      const result = await response.json();
      setData(result);
      setError(null);
    } catch (err) {
      console.error('Assistant V2 fetch error:', err);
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
      if (token && isMounted) {
        const authToken = token || localStorage.getItem('accessToken');
        if (!authToken) {
          if (isMounted) {
            setError('Non authentifié');
            setLoading(false);
          }
          return;
        }

        try {
          const response = await fetch(`${API}/api/cockpits/v2/assistant`, {
            headers: {
              'Authorization': `Bearer ${authToken}`,
              'Content-Type': 'application/json'
            }
          });

          if (!response.ok) {
            const errData = await response.json().catch(() => ({}));
            throw new Error(errData.detail || 'Erreur de chargement');
          }

          const result = await response.json();
          if (isMounted) {
            setData(result);
            setError(null);
          }
        } catch (err) {
          console.error('Assistant V2 fetch error:', err);
          if (isMounted) {
            setError(err.message);
          }
        } finally {
          if (isMounted) {
            setLoading(false);
            setRefreshing(false);
          }
        }
      }
    };
    
    loadData();
    
    // Refresh every 3 minutes
    intervalId = setInterval(() => {
      if (token && isMounted) {
        setRefreshing(true);
        loadData();
      }
    }, 3 * 60 * 1000);
    
    return () => {
      isMounted = false;
      if (intervalId) clearInterval(intervalId);
    };
  }, [API, token]);

  const handleNavigate = (href) => {
    if (href.startsWith('http')) {
      window.open(href, '_blank');
    } else {
      navigate(href);
    }
  };

  const handleAcceptHandoff = async (handoffId) => {
    const authToken = token || localStorage.getItem('accessToken');
    try {
      await fetch(`${API}/api/cockpits/v2/handoffs/${handoffId}/accept`, {
        method: 'POST',
        headers: { 'Authorization': `Bearer ${authToken}` }
      });
      fetchAssistantData(true);
    } catch (err) {
      console.error('Accept handoff error:', err);
    }
  };

  // Loading state
  if (loading) {
    return (
      <div className="cockpit-assistant-v2 loading" data-testid="cockpit-assistant-v2">
        <div className="assistant-header">
          <div className="header-title">
            <Target size={22} className="header-icon" />
            <span>Assistant</span>
          </div>
        </div>
        <div className="assistant-loading">
          <RefreshCw size={24} className="spin" />
          <span>Chargement de vos missions...</span>
        </div>
      </div>
    );
  }

  // Error state
  if (error) {
    return (
      <div className="cockpit-assistant-v2 error" data-testid="cockpit-assistant-v2">
        <div className="assistant-header">
          <div className="header-title">
            <Target size={22} className="header-icon" />
            <span>Assistant</span>
          </div>
        </div>
        <div className="assistant-error">
          <AlertCircle size={20} />
          <span>{error}</span>
          <button onClick={() => fetchAssistantData()} className="retry-btn-v2">
            Réessayer
          </button>
        </div>
      </div>
    );
  }

  if (!data) return null;

  const { greeting, missions, risks, quick_actions, counters, pending_handoffs } = data;
  const criticalRisks = risks.filter(r => r.severity === 'critical');
  const warningRisks = risks.filter(r => r.severity === 'warning' || r.severity === 'info');

  // Get top counters to display
  const counterEntries = Object.entries(counters.counters || {}).slice(0, 5);

  return (
    <div className={`cockpit-assistant-v2 ${compact ? 'compact' : ''}`} data-testid="cockpit-assistant-v2">
      {/* Header */}
      <div className="assistant-header">
        <div className="header-left">
          <div className="header-title">
            <Target size={22} className="header-icon" />
            <span>Aujourd'hui</span>
          </div>
          <p className="greeting">{greeting}</p>
        </div>
        <div className="header-right">
          <button 
            className={`refresh-btn-v2 ${refreshing ? 'refreshing' : ''}`}
            onClick={() => fetchAssistantData(true)}
            disabled={refreshing}
            title="Actualiser"
          >
            <RefreshCw size={16} className={refreshing ? 'spin' : ''} />
          </button>
        </div>
      </div>

      {/* Counters Row */}
      {counterEntries.length > 0 && (
        <div className="counters-row-v2">
          {counterEntries.map(([key, value]) => {
            // French translations for counter keys
            const translations = {
              'releases_pending': 'En attente',
              'pending_approvals': 'Approbations',
              'total_artists': 'Artistes',
              'total_releases': 'Releases',
              'active_tasks': 'Tâches',
              'overdue': 'En retard',
              'active_members': 'Membres',
              'pending_requests': 'Demandes',
              'active_sessions': 'Sessions',
              'my_tasks': 'Mes tâches',
              'my_releases': 'Mes sorties',
              'documents': 'Documents',
              'unassigned': 'Non assigné',
              'total_tasks': 'Total tâches',
              'completed': 'Terminé',
              'in_progress': 'En cours',
              'pending': 'En attente',
              'critical': 'Critique'
            };
            const label = translations[key] || key.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
            const displayLabel = label.length > 12 ? label.substring(0, 10) + '...' : label;
            const isWarning = key.includes('overdue') || key.includes('pending');
            const isCritical = key.includes('critical') || (key.includes('overdue') && value > 3);
            return (
              <CounterPill 
                key={key}
                label={displayLabel}
                value={value}
                variant={isCritical ? 'critical' : isWarning && value > 0 ? 'warning' : 'default'}
              />
            );
          })}
        </div>
      )}

      {/* Pending Handoffs */}
      {pending_handoffs && pending_handoffs.length > 0 && (
        <div className="handoffs-section">
          <h4><Bell size={16} /> Transferts en attente ({pending_handoffs.length})</h4>
          {pending_handoffs.slice(0, 2).map(handoff => (
            <HandoffNotification 
              key={handoff.id} 
              handoff={handoff} 
              onAccept={handleAcceptHandoff}
            />
          ))}
        </div>
      )}

      {/* Section Tabs */}
      <div className="section-tabs">
        <button 
          className={`tab-btn ${activeSection === 'missions' ? 'active' : ''}`}
          onClick={() => setActiveSection('missions')}
        >
          <Target size={16} />
          Missions
          {missions.length > 0 && <span className="tab-badge">{missions.length}</span>}
        </button>
        <button 
          className={`tab-btn ${activeSection === 'risks' ? 'active' : ''}`}
          onClick={() => setActiveSection('risks')}
        >
          <AlertTriangle size={16} />
          Risques
          {risks.length > 0 && <span className="tab-badge danger">{risks.length}</span>}
        </button>
        <button 
          className={`tab-btn ${activeSection === 'actions' ? 'active' : ''}`}
          onClick={() => setActiveSection('actions')}
        >
          <Zap size={16} />
          Actions
        </button>
      </div>

      {/* Missions Section */}
      {activeSection === 'missions' && (
        <div className="missions-section">
          {missions.length === 0 ? (
            <div className="empty-section">
              <CheckCircle2 size={24} />
              <span>Aucune mission urgente. Excellent !</span>
            </div>
          ) : (
            <div className="missions-grid">
              {missions.map(mission => (
                <MissionCard 
                  key={mission.id} 
                  mission={mission} 
                  onClick={handleNavigate}
                />
              ))}
            </div>
          )}
        </div>
      )}

      {/* Risks Section */}
      {activeSection === 'risks' && (
        <div className="risks-section">
          {risks.length === 0 ? (
            <div className="empty-section success">
              <CheckCircle2 size={24} />
              <span>Aucun risque détecté. Tout va bien !</span>
            </div>
          ) : (
            <>
              {criticalRisks.length > 0 && (
                <div className="risk-group critical">
                  <h5>Critiques ({criticalRisks.length})</h5>
                  {criticalRisks.map(risk => (
                    <RiskAlert key={risk.id} risk={risk} onClick={handleNavigate} />
                  ))}
                </div>
              )}
              {warningRisks.length > 0 && (
                <div className="risk-group warning">
                  <h5>Avertissements ({warningRisks.length})</h5>
                  {warningRisks.map(risk => (
                    <RiskAlert key={risk.id} risk={risk} onClick={handleNavigate} />
                  ))}
                </div>
              )}
            </>
          )}
        </div>
      )}

      {/* Quick Actions Section */}
      {activeSection === 'actions' && (
        <div className="actions-section">
          <div className="actions-grid">
            {quick_actions.map(action => (
              <QuickActionButton 
                key={action.id} 
                action={action} 
                onClick={handleNavigate}
              />
            ))}
          </div>
        </div>
      )}

      {/* Footer */}
      <div className="assistant-footer">
        <span className="workspace-info">{data.workspace_name}</span>
        {data.department && (
          <span className="department-info">{data.department}</span>
        )}
        <span className="generated-time">
          {new Date(data.generated_at).toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' })}
        </span>
      </div>
    </div>
  );
};

export default CockpitAssistantV2;
