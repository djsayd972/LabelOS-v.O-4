// LabelOS V3 - Pending Request Inbox for Admins
// Shows all pending access requests with approve/reject actions
// NON-DESTRUCTIVE: Uses existing /api/enterprise endpoints

import { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../Auth';
import { 
  Inbox, Clock, CheckCircle, XCircle, User, Mail, 
  MessageSquare, Building2, RefreshCw, Filter, Bell
} from 'lucide-react';
import './PendingRequestInbox.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

// Request card component
const RequestCard = ({ request, onApprove, onReject, loading }) => {
  const [rejecting, setRejecting] = useState(false);
  const [approving, setApproving] = useState(false);

  const handleApprove = async () => {
    setApproving(true);
    await onApprove(request.id);
    setApproving(false);
  };

  const handleReject = async () => {
    if (!window.confirm('Êtes-vous sûr de vouloir refuser cette demande ?')) return;
    setRejecting(true);
    await onReject(request.id);
    setRejecting(false);
  };

  return (
    <div className="request-card" data-testid={`request-${request.id}`}>
      <div className="request-header">
        <div className="request-avatar">
          {request.name?.charAt(0)?.toUpperCase() || '?'}
        </div>
        <div className="request-info">
          <h4>{request.name}</h4>
          <span className="request-email">
            <Mail size={14} /> {request.email}
          </span>
        </div>
        <div className="request-time">
          <Clock size={14} />
          {new Date(request.created_at).toLocaleDateString('fr-FR', {
            day: 'numeric',
            month: 'short',
            hour: '2-digit',
            minute: '2-digit'
          })}
        </div>
      </div>

      {request.message && (
        <div className="request-message">
          <MessageSquare size={14} />
          <p>"{request.message}"</p>
        </div>
      )}

      <div className="request-actions">
        <button 
          onClick={handleReject}
          disabled={rejecting || approving}
          className="btn-reject"
          data-testid={`reject-${request.id}`}
        >
          <XCircle size={16} />
          {rejecting ? 'Refus...' : 'Refuser'}
        </button>
        <button 
          onClick={handleApprove}
          disabled={rejecting || approving}
          className="btn-approve"
          data-testid={`approve-${request.id}`}
        >
          <CheckCircle size={16} />
          {approving ? 'Approbation...' : 'Approuver'}
        </button>
      </div>
    </div>
  );
};

// Approval result modal
const ApprovalResultModal = ({ result, onClose }) => {
  const copyUrl = () => {
    navigator.clipboard.writeText(result.activation_url);
    alert('URL copiée !');
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content approval-result" onClick={e => e.stopPropagation()}>
        <div className="result-icon success">
          <CheckCircle size={48} />
        </div>
        <h3>Demande approuvée</h3>
        <p>Partagez ce lien d'activation avec le nouveau membre :</p>
        
        <div className="activation-url-box">
          <code>{result.activation_url}</code>
          <button onClick={copyUrl} className="copy-btn">
            Copier
          </button>
        </div>

        <p className="note">Aucun email ne sera envoyé. Partagez ce lien manuellement.</p>

        <button onClick={onClose} className="btn-primary">
          Terminé
        </button>
      </div>
    </div>
  );
};

// Main Inbox component
export const PendingRequestInbox = ({ compact = false }) => {
  const { token, user } = useAuth();
  const [requests, setRequests] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [approvalResult, setApprovalResult] = useState(null);

  const workspaceId = user?.tenant_id;

  // Fetch pending requests
  const fetchRequests = useCallback(async () => {
    if (!workspaceId || !token) return;

    setLoading(true);
    setError(null);

    try {
      const res = await fetch(
        `${API_URL}/api/enterprise/workspaces/${workspaceId}/admin/pending-requests`,
        { headers: { 'Authorization': `Bearer ${token}` } }
      );

      if (!res.ok) {
        throw new Error('Erreur lors du chargement des demandes');
      }

      const data = await res.json();
      setRequests(data.pending_requests || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [workspaceId, token]);

  useEffect(() => {
    fetchRequests();
  }, [fetchRequests]);

  // Handle approve
  const handleApprove = async (requestId) => {
    try {
      const res = await fetch(
        `${API_URL}/api/enterprise/workspaces/${workspaceId}/admin/approve-request/${requestId}`,
        {
          method: 'POST',
          headers: { 'Authorization': `Bearer ${token}` }
        }
      );

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || 'Erreur lors de l\'approbation');
      }

      const data = await res.json();
      setApprovalResult(data);
      fetchRequests();
    } catch (err) {
      alert(err.message);
    }
  };

  // Handle reject
  const handleReject = async (requestId) => {
    try {
      const res = await fetch(
        `${API_URL}/api/enterprise/workspaces/${workspaceId}/admin/reject-request/${requestId}`,
        {
          method: 'POST',
          headers: { 'Authorization': `Bearer ${token}` }
        }
      );

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || 'Erreur lors du refus');
      }

      fetchRequests();
    } catch (err) {
      alert(err.message);
    }
  };

  // Compact mode - just badge
  if (compact) {
    return (
      <div className="inbox-badge-wrap" data-testid="inbox-badge">
        {requests.length > 0 && (
          <span className="inbox-badge">{requests.length}</span>
        )}
      </div>
    );
  }

  // Loading state
  if (loading) {
    return (
      <div className="pending-inbox loading" data-testid="inbox-loading">
        <div className="loading-spinner">Chargement...</div>
      </div>
    );
  }

  // Error state
  if (error) {
    return (
      <div className="pending-inbox error" data-testid="inbox-error">
        <p>{error}</p>
        <button onClick={fetchRequests} className="btn-secondary">
          Réessayer
        </button>
      </div>
    );
  }

  // Empty state
  if (requests.length === 0) {
    return (
      <div className="pending-inbox empty" data-testid="inbox-empty">
        <div className="empty-icon">
          <Inbox size={48} />
        </div>
        <h3>Aucune demande en attente</h3>
        <p>Les nouvelles demandes d'accès apparaîtront ici</p>
        <button onClick={fetchRequests} className="btn-secondary">
          <RefreshCw size={16} /> Actualiser
        </button>
      </div>
    );
  }

  // Requests list
  return (
    <div className="pending-inbox" data-testid="pending-inbox">
      <div className="inbox-header">
        <div className="inbox-title">
          <Bell size={20} />
          <h2>Demandes d'accès</h2>
          <span className="request-count">{requests.length}</span>
        </div>
        <button onClick={fetchRequests} className="refresh-btn">
          <RefreshCw size={16} />
        </button>
      </div>

      <div className="requests-list">
        {requests.map(req => (
          <RequestCard
            key={req.id}
            request={req}
            onApprove={handleApprove}
            onReject={handleReject}
          />
        ))}
      </div>

      {/* Approval result modal */}
      {approvalResult && (
        <ApprovalResultModal
          result={approvalResult}
          onClose={() => setApprovalResult(null)}
        />
      )}
    </div>
  );
};

export default PendingRequestInbox;
