// Enterprise Admin Member Panel for LabelOS
// Admin-driven member creation and management

import { useState, useEffect, useCallback } from 'react';
import { useAuth } from './Auth';
import { useI18n } from '../i18n';
import { 
  Users, UserPlus, UserCheck, UserX, Clock, Shield, 
  MoreVertical, Copy, RefreshCw, Search, AlertCircle,
  CheckCircle, XCircle, Pause, Play, Key, ChevronDown
} from 'lucide-react';
import './EnterpriseAdminPanel.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

// Status badge
const StatusBadge = ({ status }) => {
  const configs = {
    ACTIVE: { color: 'green', icon: CheckCircle, label: 'Active' },
    INVITED: { color: 'blue', icon: Clock, label: 'Invited' },
    PENDING: { color: 'orange', icon: AlertCircle, label: 'Pending' },
    SUSPENDED: { color: 'red', icon: Pause, label: 'Suspended' },
    REMOVED: { color: 'gray', icon: XCircle, label: 'Removed' }
  };
  const config = configs[status] || configs.REMOVED;
  const Icon = config.icon;
  return (
    <span className={`status-badge status-${config.color}`}>
      <Icon size={14} /> {config.label}
    </span>
  );
};

// Role badge
const RoleBadge = ({ role }) => {
  const labels = {
    SYSTEM_ADMIN: 'System Admin',
    LABEL_ADMIN: 'Label Admin',
    OPS_MANAGER: 'Ops Manager',
    CREATIVE_USER: 'Creative',
    ARTIST_USER: 'Artist',
    FINANCE_RESTRICT: 'Finance',
    PARTNER_VIEW: 'Partner'
  };
  return (
    <span className="role-badge">
      <Shield size={12} /> {labels[role] || role}
    </span>
  );
};

// Create Member Modal
const CreateMemberModal = ({ onClose, onCreate, workspaceId }) => {
  const [displayName, setDisplayName] = useState('');
  const [email, setEmail] = useState('');
  const [role, setRole] = useState('PARTNER_VIEW');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');

  const roles = [
    { value: 'SYSTEM_ADMIN', label: 'System Admin', desc: 'Full control' },
    { value: 'LABEL_ADMIN', label: 'Label Admin', desc: 'Admin without billing' },
    { value: 'OPS_MANAGER', label: 'Ops Manager', desc: 'Operations' },
    { value: 'CREATIVE_USER', label: 'Creative User', desc: 'Tasks & planning' },
    { value: 'ARTIST_USER', label: 'Artist User', desc: 'Limited access' },
    { value: 'FINANCE_RESTRICT', label: 'Finance', desc: 'Finance docs only' },
    { value: 'PARTNER_VIEW', label: 'Partner View', desc: 'Read-only' }
  ];

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!displayName.trim()) return;

    setLoading(true);
    setError('');

    try {
      const res = await onCreate({
        display_name: displayName,
        email: email || null,
        role
      });
      setResult(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  if (result) {
    return (
      <div className="modal-overlay" data-testid="create-member-result">
        <div className="modal-content result-modal">
          <div className="result-icon">
            <CheckCircle size={48} />
          </div>
          <h3>Member Created</h3>
          <p>Share this activation URL with <strong>{result.display_name}</strong>:</p>
          
          <div className="activation-url-box">
            <code>{result.activation_url}</code>
            <button 
              onClick={() => {
                navigator.clipboard.writeText(result.activation_url);
                alert('URL copied!');
              }}
              data-testid="copy-activation-url"
            >
              <Copy size={16} /> Copy
            </button>
          </div>

          <div className="result-info">
            <p><strong>Role:</strong> {result.role}</p>
            <p><strong>Expires:</strong> {new Date(result.expires_at).toLocaleDateString()}</p>
          </div>

          <p className="note">No email will be sent. Share this URL manually.</p>

          <div className="modal-actions">
            <button onClick={onClose} className="btn-primary">Done</button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="modal-overlay" data-testid="create-member-modal">
      <div className="modal-content">
        <h3><UserPlus size={24} /> Create Team Member</h3>
        
        <form onSubmit={handleSubmit}>
          {error && (
            <div className="error-box">
              <XCircle size={18} /> {error}
            </div>
          )}

          <div className="form-group">
            <label>Display Name *</label>
            <input
              type="text"
              value={displayName}
              onChange={(e) => setDisplayName(e.target.value)}
              placeholder="John Doe"
              required
              data-testid="member-name-input"
            />
          </div>

          <div className="form-group">
            <label>Email (optional)</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="john@example.com"
              data-testid="member-email-input"
            />
            <span className="help-text">Email is optional. Activation is via URL token.</span>
          </div>

          <div className="form-group">
            <label>Role</label>
            <select 
              value={role} 
              onChange={(e) => setRole(e.target.value)}
              data-testid="member-role-select"
            >
              {roles.map(r => (
                <option key={r.value} value={r.value}>
                  {r.label} - {r.desc}
                </option>
              ))}
            </select>
          </div>

          <div className="modal-actions">
            <button type="button" onClick={onClose} className="btn-secondary">
              Cancel
            </button>
            <button type="submit" disabled={loading} className="btn-primary">
              {loading ? 'Creating...' : 'Create Member'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

// Pending Requests Panel
const PendingRequestsPanel = ({ workspaceId, token, onRefresh }) => {
  const [requests, setRequests] = useState([]);
  const [loading, setLoading] = useState(true);

  const fetchRequests = useCallback(async () => {
    try {
      const res = await fetch(
        `${API_URL}/api/enterprise/workspaces/${workspaceId}/admin/pending-requests`,
        { headers: { 'Authorization': `Bearer ${token}` }}
      );
      if (res.ok) {
        const data = await res.json();
        setRequests(data.pending_requests || []);
      }
    } catch (err) {
      console.error('Failed to fetch requests:', err);
    } finally {
      setLoading(false);
    }
  }, [workspaceId, token]);

  useEffect(() => {
    fetchRequests();
  }, [fetchRequests]);

  const handleApprove = async (requestId) => {
    try {
      const res = await fetch(
        `${API_URL}/api/enterprise/workspaces/${workspaceId}/admin/approve-request/${requestId}`,
        {
          method: 'POST',
          headers: { 'Authorization': `Bearer ${token}` }
        }
      );
      
      if (res.ok) {
        const data = await res.json();
        alert(`Request approved!\n\nActivation URL:\n${data.activation_url}`);
        fetchRequests();
        onRefresh();
      } else {
        const err = await res.json();
        alert(`Error: ${err.detail}`);
      }
    } catch (err) {
      alert(`Error: ${err.message}`);
    }
  };

  const handleReject = async (requestId) => {
    if (!window.confirm('Are you sure you want to reject this request?')) return;
    
    try {
      const res = await fetch(
        `${API_URL}/api/enterprise/workspaces/${workspaceId}/admin/reject-request/${requestId}`,
        {
          method: 'POST',
          headers: { 'Authorization': `Bearer ${token}` }
        }
      );
      
      if (res.ok) {
        fetchRequests();
      } else {
        const err = await res.json();
        alert(`Error: ${err.detail}`);
      }
    } catch (err) {
      alert(`Error: ${err.message}`);
    }
  };

  if (loading) return <div className="loading-spinner">Loading...</div>;
  if (requests.length === 0) return null;

  return (
    <div className="pending-requests-panel" data-testid="pending-requests">
      <h3><AlertCircle size={20} /> Pending Access Requests ({requests.length})</h3>
      
      <div className="requests-list">
        {requests.map(req => (
          <div key={req.id} className="request-item">
            <div className="request-info">
              <strong>{req.name}</strong>
              <span>{req.email}</span>
              {req.message && <p className="request-message">"{req.message}"</p>}
              <span className="request-date">
                {new Date(req.created_at).toLocaleDateString()}
              </span>
            </div>
            <div className="request-actions">
              <button 
                onClick={() => handleApprove(req.id)}
                className="btn-approve"
                data-testid={`approve-${req.id}`}
              >
                <CheckCircle size={16} /> Approve
              </button>
              <button 
                onClick={() => handleReject(req.id)}
                className="btn-reject"
                data-testid={`reject-${req.id}`}
              >
                <XCircle size={16} /> Reject
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

// Main Admin Panel
export const EnterpriseAdminPanel = () => {
  const { user, token } = useAuth();
  const { t } = useI18n();
  const [members, setMembers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('ACTIVE');
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [actionMenu, setActionMenu] = useState(null);

  const workspaceId = user?.tenant_id;

  const fetchMembers = useCallback(async () => {
    if (!workspaceId || !token) return;
    
    setLoading(true);
    try {
      const res = await fetch(
        `${API_URL}/api/enterprise/workspaces/${workspaceId}/members`,
        { headers: { 'Authorization': `Bearer ${token}` }}
      );
      
      if (res.ok) {
        const data = await res.json();
        setMembers(data.members || []);
      }
    } catch (err) {
      console.error('Failed to fetch members:', err);
    } finally {
      setLoading(false);
    }
  }, [workspaceId, token]);

  useEffect(() => {
    fetchMembers();
  }, [fetchMembers]);

  const handleCreateMember = async (data) => {
    const res = await fetch(
      `${API_URL}/api/enterprise/workspaces/${workspaceId}/admin/create-member`,
      {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(data)
      }
    );

    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Failed to create member');
    }

    fetchMembers();
    return await res.json();
  };

  const handleAction = async (action, membershipId) => {
    setActionMenu(null);

    const confirmActions = ['suspend-member', 'remove-member'];
    if (confirmActions.includes(action)) {
      if (!window.confirm(`Are you sure you want to ${action.replace('-', ' ')}?`)) {
        return;
      }
    }

    try {
      const res = await fetch(
        `${API_URL}/api/enterprise/workspaces/${workspaceId}/admin/${action}/${membershipId}`,
        {
          method: 'POST',
          headers: { 'Authorization': `Bearer ${token}` }
        }
      );

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || `Failed to ${action}`);
      }

      fetchMembers();
    } catch (err) {
      alert(err.message);
    }
  };

  // Filter members
  const filteredMembers = members.filter(m => {
    const matchesTab = activeTab === 'ALL' || m.status === activeTab;
    const matchesSearch = !searchQuery || 
      m.display_name?.toLowerCase().includes(searchQuery.toLowerCase()) ||
      m.email?.toLowerCase().includes(searchQuery.toLowerCase());
    return matchesTab && matchesSearch;
  });

  // Status counts
  const counts = {
    ALL: members.length,
    ACTIVE: members.filter(m => m.status === 'ACTIVE').length,
    INVITED: members.filter(m => m.status === 'INVITED').length,
    SUSPENDED: members.filter(m => m.status === 'SUSPENDED').length
  };

  return (
    <div className="enterprise-admin-panel" data-testid="enterprise-admin-panel">
      <div className="panel-header">
        <div className="header-left">
          <h1><Users size={28} /> Team Members</h1>
          <p>Manage workspace access and permissions</p>
        </div>
        <div className="header-actions">
          <button onClick={fetchMembers} className="btn-refresh">
            <RefreshCw size={18} />
          </button>
          <button 
            onClick={() => setShowCreateModal(true)}
            className="btn-primary"
            data-testid="create-member-btn"
          >
            <UserPlus size={18} /> Create Member
          </button>
        </div>
      </div>

      {/* Pending Requests */}
      <PendingRequestsPanel 
        workspaceId={workspaceId} 
        token={token} 
        onRefresh={fetchMembers}
      />

      {/* Tabs */}
      <div className="panel-tabs">
        {['ALL', 'ACTIVE', 'INVITED', 'SUSPENDED'].map(tab => (
          <button
            key={tab}
            className={`tab-btn ${activeTab === tab ? 'active' : ''}`}
            onClick={() => setActiveTab(tab)}
          >
            {tab === 'ALL' ? 'All' : tab.charAt(0) + tab.slice(1).toLowerCase()}
            <span className="tab-count">{counts[tab] || 0}</span>
          </button>
        ))}
      </div>

      {/* Search */}
      <div className="search-bar">
        <Search size={18} />
        <input
          type="text"
          placeholder="Search members..."
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
        />
      </div>

      {/* Members Table */}
      {loading ? (
        <div className="loading-state">Loading members...</div>
      ) : filteredMembers.length === 0 ? (
        <div className="empty-state">
          <Users size={48} />
          <h3>No members found</h3>
          <p>Create your first team member to get started.</p>
          <button onClick={() => setShowCreateModal(true)} className="btn-primary">
            <UserPlus size={18} /> Create Member
          </button>
        </div>
      ) : (
        <div className="members-table-wrap">
          <table className="members-table">
            <thead>
              <tr>
                <th>Member</th>
                <th>Role</th>
                <th>Status</th>
                <th>Added</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {filteredMembers.map(member => (
                <tr key={member.id} className="member-row">
                  <td>
                    <div className="member-info">
                      <div className="member-avatar">
                        {member.display_name?.charAt(0)?.toUpperCase() || '?'}
                      </div>
                      <div className="member-details">
                        <span className="member-name">
                          {member.display_name}
                          {member.user_id === user?.id && <span className="you-badge">You</span>}
                        </span>
                        <span className="member-email">{member.email || 'No email'}</span>
                      </div>
                    </div>
                  </td>
                  <td><RoleBadge role={member.role} /></td>
                  <td><StatusBadge status={member.status} /></td>
                  <td className="date-cell">{new Date(member.created_at).toLocaleDateString()}</td>
                  <td className="actions-cell">
                    {member.user_id !== user?.id && (
                      <div className="actions-dropdown">
                        <button 
                          onClick={() => setActionMenu(actionMenu === member.id ? null : member.id)}
                          className="actions-trigger"
                        >
                          <MoreVertical size={18} />
                        </button>
                        {actionMenu === member.id && (
                          <div className="actions-menu">
                            {member.status === 'ACTIVE' && (
                              <>
                                <button onClick={() => handleAction('suspend-member', member.id)}>
                                  <Pause size={14} /> Suspend
                                </button>
                                <button onClick={() => handleAction('remove-member', member.id)} className="danger">
                                  <UserX size={14} /> Remove
                                </button>
                              </>
                            )}
                            {member.status === 'SUSPENDED' && (
                              <>
                                <button onClick={() => handleAction('unsuspend-member', member.id)}>
                                  <Play size={14} /> Unsuspend
                                </button>
                                <button onClick={() => handleAction('remove-member', member.id)} className="danger">
                                  <UserX size={14} /> Remove
                                </button>
                              </>
                            )}
                            {member.status === 'INVITED' && (
                              <button onClick={() => {
                                // Copy activation URL
                                const url = `${window.location.origin}/activate?token=${member.activation_token}`;
                                navigator.clipboard.writeText(url);
                                alert('Activation URL copied!');
                                setActionMenu(null);
                              }}>
                                <Copy size={14} /> Copy Activation URL
                              </button>
                            )}
                          </div>
                        )}
                      </div>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Create Member Modal */}
      {showCreateModal && (
        <CreateMemberModal
          onClose={() => setShowCreateModal(false)}
          onCreate={handleCreateMember}
          workspaceId={workspaceId}
        />
      )}
    </div>
  );
};

export default EnterpriseAdminPanel;
