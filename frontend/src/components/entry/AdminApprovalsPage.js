// LabelOS P0 - Admin Approvals Center
// Route: /admin/approvals
// Shows pending requests, invited users, active members summary

import { useState, useEffect, useCallback } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../Auth';
import { 
  ArrowLeft, Users, Clock, CheckCircle, XCircle, 
  Shield, Mail, MessageSquare, UserPlus, RefreshCw,
  ChevronDown, ChevronUp
} from 'lucide-react';
import './AdminApprovalsPage.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

// Role options for approval
const ROLES = [
  { value: 'PARTNER_VIEW', label: 'Partner (lecture seule)' },
  { value: 'ARTIST_USER', label: 'Artiste' },
  { value: 'CREATIVE_USER', label: 'Créatif' },
  { value: 'OPS_MANAGER', label: 'Ops Manager' },
  { value: 'FINANCE_RESTRICT', label: 'Finance' },
  { value: 'LABEL_ADMIN', label: 'Admin Label' }
];

// Department options for approval
const DEPARTMENTS = [
  { value: 'DIRECTION', label: 'Direction' },
  { value: 'A&R', label: 'A&R (Artists & Repertoire)' },
  { value: 'MARKETING', label: 'Marketing' },
  { value: 'FINANCE', label: 'Finance' },
  { value: 'LEGAL', label: 'Juridique' },
  { value: 'PRODUCTION', label: 'Production' },
  { value: 'DISTRIBUTION', label: 'Distribution' },
  { value: 'CREATIVE', label: 'Créatif' },
  { value: 'SUPPORT', label: 'Support' }
];

// Pending Request Card
const PendingRequestCard = ({ request, onApprove, onReject }) => {
  const [selectedRole, setSelectedRole] = useState('PARTNER_VIEW');
  const [selectedDepartment, setSelectedDepartment] = useState('A&R');
  const [loading, setLoading] = useState(false);
  const [showRoleSelect, setShowRoleSelect] = useState(false);
  const [showDeptSelect, setShowDeptSelect] = useState(false);

  const handleApprove = async () => {
    setLoading(true);
    await onApprove(request.id, selectedRole, selectedDepartment);
    setLoading(false);
  };

  const handleReject = async () => {
    if (!window.confirm('Êtes-vous sûr de vouloir refuser cette demande ?')) return;
    setLoading(true);
    await onReject(request.id);
    setLoading(false);
  };

  return (
    <div className="approval-card" data-testid={`approval-${request.id}`}>
      <div className="card-header">
        <div className="user-avatar">
          {request.display_name?.charAt(0)?.toUpperCase() || '?'}
        </div>
        <div className="user-info">
          <h4>{request.display_name}</h4>
          {request.email && (
            <span className="user-email">
              <Mail size={14} /> {request.email}
            </span>
          )}
        </div>
        <span className="request-time">
          <Clock size={14} />
          {new Date(request.requested_at || request.created_at).toLocaleDateString('fr-FR', {
            day: 'numeric',
            month: 'short'
          })}
        </span>
      </div>

      {request.request_message && (
        <div className="request-message">
          <MessageSquare size={14} />
          <p>"{request.request_message}"</p>
        </div>
      )}

      <div className="card-actions">
        {/* Role selection */}
        <div className="role-select-wrap">
          <button 
            className="role-select-btn"
            onClick={() => { setShowRoleSelect(!showRoleSelect); setShowDeptSelect(false); }}
          >
            Rôle: {ROLES.find(r => r.value === selectedRole)?.label}
            {showRoleSelect ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
          </button>
          {showRoleSelect && (
            <div className="role-dropdown">
              {ROLES.map(role => (
                <button
                  key={role.value}
                  className={selectedRole === role.value ? 'active' : ''}
                  onClick={() => {
                    setSelectedRole(role.value);
                    setShowRoleSelect(false);
                  }}
                >
                  {role.label}
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Department selection */}
        <div className="role-select-wrap">
          <button 
            className="role-select-btn"
            onClick={() => { setShowDeptSelect(!showDeptSelect); setShowRoleSelect(false); }}
          >
            Dept: {DEPARTMENTS.find(d => d.value === selectedDepartment)?.label}
            {showDeptSelect ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
          </button>
          {showDeptSelect && (
            <div className="role-dropdown">
              {DEPARTMENTS.map(dept => (
                <button
                  key={dept.value}
                  className={selectedDepartment === dept.value ? 'active' : ''}
                  onClick={() => {
                    setSelectedDepartment(dept.value);
                    setShowDeptSelect(false);
                  }}
                >
                  {dept.label}
                </button>
              ))}
            </div>
          )}
        </div>

        <div className="action-buttons">
          <button 
            onClick={handleReject}
            disabled={loading}
            className="btn-reject"
            data-testid={`reject-${request.id}`}
          >
            <XCircle size={16} />
            Refuser
          </button>
          <button 
            onClick={handleApprove}
            disabled={loading}
            className="btn-approve"
            data-testid={`approve-${request.id}`}
          >
            <CheckCircle size={16} />
            {loading ? 'Approbation...' : 'Approuver'}
          </button>
        </div>
      </div>
    </div>
  );
};

// Invited User Card
const InvitedCard = ({ member }) => {
  return (
    <div className="invited-card">
      <div className="user-avatar">
        {member.display_name?.charAt(0)?.toUpperCase() || '?'}
      </div>
      <div className="user-info">
        <h4>{member.display_name}</h4>
        <span className="role-badge">{member.role}</span>
      </div>
      <span className="status-badge invited">
        <Clock size={14} /> En attente d'activation
      </span>
    </div>
  );
};

// Members Summary
const MembersSummary = ({ summary }) => {
  if (!summary) return null;

  return (
    <div className="members-summary">
      <h3><Users size={18} /> Membres actifs: {summary.total}</h3>
      <div className="role-breakdown">
        {Object.entries(summary.by_role || {}).map(([role, count]) => (
          <div key={role} className="role-item">
            <span className="role-name">{role}</span>
            <span className="role-count">{count}</span>
          </div>
        ))}
      </div>
    </div>
  );
};

// Main Component
export const AdminApprovalsPage = () => {
  const navigate = useNavigate();
  const { token, user } = useAuth();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchApprovals = useCallback(async (isMounted = { current: true }) => {
    if (!token) return;
    
    setLoading(true);
    try {
      const res = await fetch(`${API_URL}/api/entry/admin/approvals`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      
      if (!isMounted.current) return;
      
      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || 'Erreur de chargement');
      }
      
      const result = await res.json();
      if (isMounted.current) {
        setData(result);
      }
    } catch (err) {
      if (isMounted.current) setError(err.message);
    } finally {
      if (isMounted.current) setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    const isMounted = { current: true };
    fetchApprovals(isMounted);
    return () => {
      isMounted.current = false;
    };
  }, [fetchApprovals]);

  // Handle approve
  const handleApprove = async (membershipId, role, department) => {
    try {
      const res = await fetch(`${API_URL}/api/entry/admin/approvals/${membershipId}/approve`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({ role, department })
      });

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || 'Erreur lors de l\'approbation');
      }

      // Refresh list
      fetchApprovals();
    } catch (err) {
      alert(err.message);
    }
  };

  // Handle reject
  const handleReject = async (membershipId) => {
    try {
      const res = await fetch(`${API_URL}/api/entry/admin/approvals/${membershipId}/reject`, {
        method: 'POST',
        headers: { 'Authorization': `Bearer ${token}` }
      });

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || 'Erreur lors du refus');
      }

      fetchApprovals();
    } catch (err) {
      alert(err.message);
    }
  };

  if (loading) {
    return (
      <div className="approvals-page loading" data-testid="approvals-loading">
        <div className="loading-spinner"></div>
        <p>Chargement...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="approvals-page error" data-testid="approvals-error">
        <Shield size={48} />
        <h2>Accès refusé</h2>
        <p>{error}</p>
        <button onClick={() => navigate('/')} className="btn-primary">
          Retour au dashboard
        </button>
      </div>
    );
  }

  return (
    <div className="approvals-page" data-testid="admin-approvals">
      <div className="approvals-container">
        {/* Header */}
        <div className="approvals-header">
          <button onClick={() => navigate('/')} className="back-btn">
            <ArrowLeft size={20} />
          </button>
          <div className="header-content">
            <Shield size={28} />
            <div>
              <h1>Centre d'approbations</h1>
              <p>Gérer les demandes d'accès et les membres</p>
            </div>
          </div>
          <button onClick={fetchApprovals} className="refresh-btn">
            <RefreshCw size={18} />
          </button>
        </div>

        {/* Pending Requests */}
        <section className="approvals-section">
          <div className="section-header">
            <h2>
              <Clock size={20} /> Demandes en attente
              {data?.pending_count > 0 && (
                <span className="count-badge">{data.pending_count}</span>
              )}
            </h2>
          </div>

          {data?.pending_requests?.length > 0 ? (
            <div className="approvals-list">
              {data.pending_requests.map(req => (
                <PendingRequestCard
                  key={req.id}
                  request={req}
                  onApprove={handleApprove}
                  onReject={handleReject}
                />
              ))}
            </div>
          ) : (
            <div className="empty-section">
              <CheckCircle size={32} />
              <p>Aucune demande en attente</p>
            </div>
          )}
        </section>

        {/* Invited Users */}
        {data?.invited_not_activated?.length > 0 && (
          <section className="approvals-section">
            <div className="section-header">
              <h2>
                <UserPlus size={20} /> Invitations en attente
                <span className="count-badge">{data.invited_count}</span>
              </h2>
            </div>
            <div className="invited-list">
              {data.invited_not_activated.map(member => (
                <InvitedCard key={member.id} member={member} />
              ))}
            </div>
          </section>
        )}

        {/* Members Summary */}
        <section className="approvals-section">
          <MembersSummary summary={data?.active_members_summary} />
          <Link to="/team-matrix" className="manage-members-link">
            Gérer les membres <ChevronDown size={16} style={{ transform: 'rotate(-90deg)' }} />
          </Link>
        </section>
      </div>
    </div>
  );
};

export default AdminApprovalsPage;
