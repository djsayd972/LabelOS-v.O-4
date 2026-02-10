// LabelOS V3 - System Admin Cockpit
// Full control: Security, Members, Audit, Workspace
// NON-DESTRUCTIVE: New UI layer

import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../Auth';
import { PendingRequestInbox } from '../entry/PendingRequestInbox';
import { DemoDataControl } from '../templates';
import { NotificationsCenter, ActivityFeed } from '../communication';
import '../templates/DemoDataControl.css';
import '../communication/NotificationsCenter.css';
import '../communication/ActivityFeed.css';
import { 
  Shield, Users, Activity, Settings, Bell, AlertTriangle,
  CheckCircle, Clock, TrendingUp, Lock, FileText, Database
} from 'lucide-react';
import './CockpitStyles.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

// Quick action card
const QuickAction = ({ icon: Icon, title, desc, onClick, badge, variant = 'default' }) => (
  <button className={`quick-action ${variant}`} onClick={onClick} data-testid={`action-${title.toLowerCase().replace(/\s/g, '-')}`}>
    <div className="action-icon">
      <Icon size={24} />
      {badge > 0 && <span className="action-badge">{badge}</span>}
    </div>
    <div className="action-content">
      <h4>{title}</h4>
      <p>{desc}</p>
    </div>
  </button>
);

// Stat card
const StatCard = ({ icon: Icon, label, value, trend, color = 'teal' }) => (
  <div className={`stat-card ${color}`}>
    <div className="stat-icon">
      <Icon size={20} />
    </div>
    <div className="stat-content">
      <span className="stat-value">{value}</span>
      <span className="stat-label">{label}</span>
    </div>
    {trend && <span className={`stat-trend ${trend > 0 ? 'up' : 'down'}`}>{trend > 0 ? '+' : ''}{trend}%</span>}
  </div>
);

// Alert item
const AlertItem = ({ type, message, time }) => (
  <div className={`alert-item ${type}`}>
    <AlertTriangle size={16} />
    <span className="alert-message">{message}</span>
    <span className="alert-time">{time}</span>
  </div>
);

export const SystemAdminCockpit = ({ user }) => {
  const navigate = useNavigate();
  const { token } = useAuth();
  const [stats, setStats] = useState({
    totalMembers: 0,
    pendingRequests: 0,
    activeUsers: 0,
    securityAlerts: 0
  });
  const [recentActivity, setRecentActivity] = useState([]);
  const [loading, setLoading] = useState(true);

  const workspaceId = user?.tenant_id;

  useEffect(() => {
    const fetchData = async () => {
      if (!workspaceId || !token) return;
      
      try {
        // Fetch workspace stats
        const [membersRes, requestsRes] = await Promise.all([
          fetch(`${API_URL}/api/workspaces/${workspaceId}/members`, {
            headers: { 'Authorization': `Bearer ${token}` }
          }),
          fetch(`${API_URL}/api/enterprise/workspaces/${workspaceId}/admin/pending-requests`, {
            headers: { 'Authorization': `Bearer ${token}` }
          })
        ]);

        if (membersRes.ok) {
          const membersData = await membersRes.json();
          setStats(prev => ({
            ...prev,
            totalMembers: membersData.members?.length || 0,
            activeUsers: membersData.members?.filter(m => m.status === 'ACTIVE').length || 0
          }));
        }

        if (requestsRes.ok) {
          const requestsData = await requestsRes.json();
          setStats(prev => ({
            ...prev,
            pendingRequests: requestsData.pending_requests?.length || 0
          }));
        }
      } catch (err) {
        console.error('Failed to fetch cockpit data:', err);
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, [workspaceId, token]);

  return (
    <div className="cockpit system-admin" data-testid="system-admin-cockpit">
      {/* Header */}
      <header className="cockpit-header">
        <div className="header-left">
          <h1>Cockpit Administrateur</h1>
          <p>Bienvenue, {user?.name}. Voici l'état de votre workspace.</p>
        </div>
        <div className="header-right">
          <NotificationsCenter />
          <button className="notification-btn" onClick={() => navigate('/admin/requests')}>
            <Bell size={20} />
            {stats.pendingRequests > 0 && <span className="notif-badge">{stats.pendingRequests}</span>}
          </button>
        </div>
      </header>

      {/* Stats Row */}
      <section className="stats-row">
        <StatCard icon={Users} label="Membres" value={stats.totalMembers} color="blue" />
        <StatCard icon={CheckCircle} label="Actifs" value={stats.activeUsers} color="green" />
        <StatCard icon={Clock} label="En attente" value={stats.pendingRequests} color="orange" />
        <StatCard icon={Shield} label="Alertes" value={stats.securityAlerts} color="red" />
      </section>

      {/* Main Grid */}
      <div className="cockpit-grid">
        {/* Quick Actions */}
        <section className="cockpit-section actions-section">
          <h2>Actions Rapides</h2>
          <div className="quick-actions-grid">
            <QuickAction 
              icon={Users} 
              title="Gérer les membres" 
              desc="Inviter, modifier, supprimer"
              onClick={() => navigate('/admin/members')}
            />
            <QuickAction 
              icon={Bell} 
              title="Demandes d'accès" 
              desc="Approuver ou refuser"
              onClick={() => navigate('/admin/requests')}
              badge={stats.pendingRequests}
              variant={stats.pendingRequests > 0 ? 'alert' : 'default'}
            />
            <QuickAction 
              icon={Shield} 
              title="Sécurité" 
              desc="Sessions, audit, logs"
              onClick={() => navigate('/admin/enterprise')}
            />
            <QuickAction 
              icon={Settings} 
              title="Paramètres" 
              desc="Configuration workspace"
              onClick={() => navigate('/settings')}
            />
          </div>
        </section>

        {/* Pending Requests Preview */}
        <section className="cockpit-section inbox-section">
          <h2>Demandes en attente</h2>
          <PendingRequestInbox />
        </section>

        {/* Security Overview */}
        <section className="cockpit-section security-section">
          <h2>Sécurité</h2>
          <div className="security-overview">
            <div className="security-item ok">
              <Lock size={18} />
              <span>Authentification</span>
              <CheckCircle size={16} className="status-icon" />
            </div>
            <div className="security-item ok">
              <Database size={18} />
              <span>Base de données</span>
              <CheckCircle size={16} className="status-icon" />
            </div>
            <div className="security-item ok">
              <FileText size={18} />
              <span>Audit logs</span>
              <CheckCircle size={16} className="status-icon" />
            </div>
          </div>
        </section>

        {/* Recent Activity */}
        <section className="cockpit-section activity-section">
          <h2>Activité Récente</h2>
          <div className="activity-feed">
            {recentActivity.length === 0 ? (
              <p className="no-activity">Aucune activité récente</p>
            ) : (
              recentActivity.map((item, idx) => (
                <div key={idx} className="activity-item">
                  <Activity size={14} />
                  <span>{item.message}</span>
                  <span className="activity-time">{item.time}</span>
                </div>
              ))
            )}
          </div>
        </section>

        {/* Demo Data Control */}
        <section className="cockpit-section demo-section">
          <DemoDataControl onDataChange={() => window.location.reload()} />
        </section>
      </div>
    </div>
  );
};

export default SystemAdminCockpit;
