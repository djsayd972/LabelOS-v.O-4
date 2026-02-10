// LabelOS V3 - Risk Alerts Component
// Shows deadline risks and overdue items
// NON-DESTRUCTIVE: New component

import { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../Auth';
import { useNavigate } from 'react-router-dom';
import { 
  AlertTriangle, Clock, Calendar, Music, ListTodo,
  ChevronRight, RefreshCw, Shield
} from 'lucide-react';
import './RiskAlerts.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

// Risk item component
const RiskItem = ({ item, type, onClick }) => {
  const Icon = type === 'release' ? Music : ListTodo;
  const isOverdue = type === 'overdue';
  
  const formatDate = (dateStr) => {
    if (!dateStr) return '';
    const date = new Date(dateStr);
    return date.toLocaleDateString('fr-FR', { day: 'numeric', month: 'short' });
  };

  const getDaysRemaining = (dateStr) => {
    if (!dateStr) return null;
    const date = new Date(dateStr);
    const now = new Date();
    const diff = Math.ceil((date - now) / (1000 * 60 * 60 * 24));
    return diff;
  };

  const days = getDaysRemaining(item.release_date || item.due_date);
  
  return (
    <div 
      className={`risk-item ${isOverdue ? 'overdue' : ''} ${type}`}
      onClick={() => onClick(item, type)}
    >
      <div className="risk-icon">
        <Icon size={16} />
      </div>
      <div className="risk-content">
        <h4>{item.title}</h4>
        <div className="risk-meta">
          <span className="risk-date">
            <Calendar size={12} />
            {formatDate(item.release_date || item.due_date)}
          </span>
          {days !== null && (
            <span className={`risk-days ${days < 0 ? 'overdue' : days <= 3 ? 'urgent' : ''}`}>
              {days < 0 ? `${Math.abs(days)}j en retard` : days === 0 ? "Aujourd'hui" : `${days}j`}
            </span>
          )}
          {item.priority && (
            <span className={`risk-priority ${item.priority}`}>{item.priority}</span>
          )}
        </div>
      </div>
      <ChevronRight size={16} className="risk-arrow" />
    </div>
  );
};

// Main Risk Alerts component
export const RiskAlerts = ({ daysAhead = 14, compact = false }) => {
  const { token } = useAuth();
  const navigate = useNavigate();
  const [risks, setRisks] = useState(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  // Fetch risks
  const fetchRisks = useCallback(async (showRefresh = false) => {
    if (showRefresh) setRefreshing(true);
    else setLoading(true);

    try {
      const res = await fetch(
        `${API_URL}/api/workflow/risks/deadlines?days_ahead=${daysAhead}`,
        { headers: { 'Authorization': `Bearer ${token}` } }
      );

      if (res.ok) {
        const data = await res.json();
        setRisks(data);
      }
    } catch (err) {
      console.error('Failed to fetch risks:', err);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, [token, daysAhead]);

  useEffect(() => {
    fetchRisks();
  }, [fetchRisks]);

  const handleRiskClick = (item, type) => {
    if (type === 'release') {
      navigate(`/pms/releases/${item.id}`);
    } else {
      navigate(`/pms/tasks/${item.id}`);
    }
  };

  const totalRisks = risks?.summary?.total_risk_items || 0;
  const hasRisks = totalRisks > 0;

  if (loading) {
    return (
      <div className={`risk-alerts ${compact ? 'compact' : ''} loading`}>
        <div className="loading-text">Analyse des risques...</div>
      </div>
    );
  }

  // Compact mode - just badge
  if (compact) {
    return (
      <div className="risk-alerts compact" data-testid="risk-alerts-compact">
        <div className={`risk-badge ${hasRisks ? 'has-risks' : 'ok'}`}>
          {hasRisks ? (
            <>
              <AlertTriangle size={14} />
              <span>{totalRisks}</span>
            </>
          ) : (
            <>
              <Shield size={14} />
              <span>OK</span>
            </>
          )}
        </div>
      </div>
    );
  }

  return (
    <div className="risk-alerts" data-testid="risk-alerts">
      <div className="alerts-header">
        <div className="header-left">
          <AlertTriangle size={18} />
          <h3>Alertes & Risques</h3>
          {hasRisks && (
            <span className="risk-count">{totalRisks}</span>
          )}
        </div>
        <button 
          onClick={() => fetchRisks(true)} 
          disabled={refreshing}
          className="refresh-btn"
        >
          <RefreshCw size={14} className={refreshing ? 'spin' : ''} />
        </button>
      </div>

      {!hasRisks ? (
        <div className="no-risks">
          <Shield size={32} />
          <p>Aucun risque détecté</p>
          <span>Toutes les deadlines sont sous contrôle</span>
        </div>
      ) : (
        <div className="risks-list">
          {/* Overdue Tasks */}
          {risks.overdue_tasks?.length > 0 && (
            <div className="risk-section overdue">
              <h4>
                <AlertTriangle size={14} />
                En retard ({risks.overdue_tasks.length})
              </h4>
              {risks.overdue_tasks.map(task => (
                <RiskItem 
                  key={task.id} 
                  item={task} 
                  type="overdue"
                  onClick={handleRiskClick}
                />
              ))}
            </div>
          )}

          {/* Releases at Risk */}
          {risks.releases_at_risk?.length > 0 && (
            <div className="risk-section releases">
              <h4>
                <Music size={14} />
                Releases à surveiller ({risks.releases_at_risk.length})
              </h4>
              {risks.releases_at_risk.map(release => (
                <RiskItem 
                  key={release.id} 
                  item={release} 
                  type="release"
                  onClick={handleRiskClick}
                />
              ))}
            </div>
          )}

          {/* Tasks Due Soon */}
          {risks.tasks_due_soon?.length > 0 && (
            <div className="risk-section tasks">
              <h4>
                <Clock size={14} />
                Deadlines proches ({risks.tasks_due_soon.length})
              </h4>
              {risks.tasks_due_soon.slice(0, 5).map(task => (
                <RiskItem 
                  key={task.id} 
                  item={task} 
                  type="task"
                  onClick={handleRiskClick}
                />
              ))}
              {risks.tasks_due_soon.length > 5 && (
                <button 
                  className="view-all-btn"
                  onClick={() => navigate('/pms/tasks?filter=due_soon')}
                >
                  Voir les {risks.tasks_due_soon.length - 5} autres
                </button>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default RiskAlerts;
