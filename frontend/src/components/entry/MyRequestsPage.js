// LabelOS P0 - My Requests Page
// Route: /requests
// Shows user's pending, approved, rejected requests

import { useState, useEffect, useCallback } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../Auth';
import { 
  ArrowLeft, Inbox, Clock, CheckCircle, XCircle, 
  Building2, ArrowRight, RefreshCw, Home
} from 'lucide-react';
import './MyRequestsPage.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

const StatusBadge = ({ status }) => {
  const config = {
    PENDING: { icon: Clock, label: 'En attente', className: 'pending' },
    ACTIVE: { icon: CheckCircle, label: 'Approuvé', className: 'active' },
    REJECTED: { icon: XCircle, label: 'Refusé', className: 'rejected' },
    INVITED: { icon: CheckCircle, label: 'Invitation', className: 'invited' }
  };
  
  const { icon: Icon, label, className } = config[status] || config.PENDING;
  
  return (
    <span className={`status-badge ${className}`}>
      <Icon size={14} /> {label}
    </span>
  );
};

const RequestCard = ({ request, onEnter }) => {
  return (
    <div className="request-card" data-testid={`request-${request.id}`}>
      <div className="request-icon">
        <Building2 size={24} />
      </div>
      <div className="request-info">
        <h4>{request.workspace_name || 'Workspace'}</h4>
        <div className="request-meta">
          <StatusBadge status={request.status} />
          <span className="request-date">
            {new Date(request.requested_at || request.created_at).toLocaleDateString('fr-FR', {
              day: 'numeric',
              month: 'short',
              year: 'numeric'
            })}
          </span>
        </div>
        {request.request_message && (
          <p className="request-message">"{request.request_message}"</p>
        )}
      </div>
      {request.status === 'ACTIVE' && (
        <button 
          className="enter-btn"
          onClick={() => onEnter(request)}
          data-testid={`enter-${request.id}`}
        >
          Entrer <ArrowRight size={16} />
        </button>
      )}
    </div>
  );
};

export const MyRequestsPage = () => {
  const navigate = useNavigate();
  const { token, isAuthenticated, user } = useAuth();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchRequests = useCallback(async () => {
    if (!token) return;
    
    setLoading(true);
    try {
      const res = await fetch(`${API_URL}/api/entry/memberships/my-requests`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      
      if (!res.ok) {
        throw new Error('Erreur lors du chargement');
      }
      
      const result = await res.json();
      setData(result);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    if (!isAuthenticated) {
      navigate('/login?redirect=/requests');
      return;
    }
    fetchRequests();
  }, [isAuthenticated, fetchRequests, navigate]);

  const handleEnterWorkspace = (request) => {
    // Navigate to main dashboard - workspace will be set
    navigate('/');
  };

  if (loading) {
    return (
      <div className="requests-page loading" data-testid="requests-loading">
        <div className="loading-spinner"></div>
        <p>Chargement...</p>
      </div>
    );
  }

  const hasAnyContent = data?.pending?.length || data?.active?.length || data?.rejected?.length;

  return (
    <div className="requests-page" data-testid="requests-page">
      <div className="requests-container">
        {/* Header */}
        <div className="requests-header">
          <button onClick={() => navigate('/welcome')} className="back-btn">
            <ArrowLeft size={20} /> Retour
          </button>
          <div className="header-content">
            <Inbox size={28} />
            <div>
              <h1>Mes demandes</h1>
              <p>Suivez l'état de vos demandes d'accès</p>
            </div>
          </div>
          <button onClick={fetchRequests} className="refresh-btn" title="Actualiser">
            <RefreshCw size={18} />
          </button>
        </div>

        {error && (
          <div className="error-banner">
            {error}
            <button onClick={fetchRequests}>Réessayer</button>
          </div>
        )}

        {!hasAnyContent ? (
          <div className="empty-state" data-testid="requests-empty">
            <Inbox size={48} />
            <h3>Aucune demande</h3>
            <p>Vous n'avez pas encore de demandes d'accès.</p>
            <button onClick={() => navigate('/join')} className="btn-primary">
              Rejoindre un label
            </button>
          </div>
        ) : (
          <div className="requests-sections">
            {/* Active memberships */}
            {data?.active?.length > 0 && (
              <section className="requests-section">
                <h3 className="section-title">
                  <CheckCircle size={18} /> Mes workspaces
                </h3>
                <div className="requests-list">
                  {data.active.map(req => (
                    <RequestCard 
                      key={req.id} 
                      request={req} 
                      onEnter={handleEnterWorkspace}
                    />
                  ))}
                </div>
              </section>
            )}

            {/* Pending requests */}
            {data?.pending?.length > 0 && (
              <section className="requests-section">
                <h3 className="section-title pending">
                  <Clock size={18} /> En attente ({data.pending.length})
                </h3>
                <div className="requests-list">
                  {data.pending.map(req => (
                    <RequestCard 
                      key={req.id} 
                      request={req} 
                      onEnter={handleEnterWorkspace}
                    />
                  ))}
                </div>
                <p className="section-hint">
                  Un administrateur doit approuver votre demande avant que vous puissiez accéder au workspace.
                </p>
              </section>
            )}

            {/* Invited */}
            {data?.invited?.length > 0 && (
              <section className="requests-section">
                <h3 className="section-title invited">
                  <CheckCircle size={18} /> Invitations ({data.invited.length})
                </h3>
                <div className="requests-list">
                  {data.invited.map(req => (
                    <RequestCard 
                      key={req.id} 
                      request={req} 
                      onEnter={handleEnterWorkspace}
                    />
                  ))}
                </div>
              </section>
            )}

            {/* Rejected requests */}
            {data?.rejected?.length > 0 && (
              <section className="requests-section">
                <h3 className="section-title rejected">
                  <XCircle size={18} /> Refusées ({data.rejected.length})
                </h3>
                <div className="requests-list">
                  {data.rejected.map(req => (
                    <RequestCard 
                      key={req.id} 
                      request={req} 
                      onEnter={handleEnterWorkspace}
                    />
                  ))}
                </div>
              </section>
            )}
          </div>
        )}

        {/* Footer - Always show back to welcome */}
        <div className="requests-footer">
          <Link to="/welcome" className="footer-link">
            <Home size={16} /> Retour à l'accueil
          </Link>
          <Link to="/join" className="footer-link">
            Rejoindre un autre label <ArrowRight size={16} />
          </Link>
        </div>
      </div>
    </div>
  );
};

export default MyRequestsPage;
