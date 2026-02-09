// Workspace Members Management Page for LabelOS
// Admin panel for managing workspace memberships

import { useState, useEffect, useCallback } from 'react';
import { useAuth } from './Auth';
import { useI18n } from '../i18n';
import { 
  Users, UserPlus, UserCheck, UserX, Clock, Shield, 
  MoreVertical, Copy, RefreshCw, Search, Filter,
  CheckCircle, XCircle, AlertCircle, Pause, Play,
  Key, Archive, ChevronDown
} from 'lucide-react';
import './WorkspaceMembers.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

// Status badge component
const StatusBadge = ({ status }) => {
  const statusConfig = {
    ACTIVE: { color: 'green', icon: CheckCircle, label: 'Active' },
    INVITED: { color: 'blue', icon: Clock, label: 'Invited' },
    PENDING: { color: 'orange', icon: AlertCircle, label: 'Pending' },
    SUSPENDED: { color: 'red', icon: Pause, label: 'Suspended' },
    REMOVED: { color: 'gray', icon: XCircle, label: 'Removed' }
  };

  const config = statusConfig[status] || statusConfig.REMOVED;
  const Icon = config.icon;

  return (
    <span className={`status-badge status-${config.color}`} data-testid={`status-${status.toLowerCase()}`}>
      <Icon size={14} />
      {config.label}
    </span>
  );
};

// Role badge component
const RoleBadge = ({ role }) => {
  const roleLabels = {
    SYSTEM_ADMIN: 'System Admin',
    LABEL_ADMIN: 'Label Admin',
    OPS_MANAGER: 'Ops Manager',
    CREATIVE_USER: 'Creative',
    ARTIST_USER: 'Artist',
    FINANCE_RESTRICT: 'Finance',
    PARTNER_VIEW: 'Partner View'
  };

  return (
    <span className="role-badge" data-testid={`role-${role.toLowerCase()}`}>
      <Shield size={12} />
      {roleLabels[role] || role}
    </span>
  );
};

// Member row component
const MemberRow = ({ member, onAction, currentUserId }) => {
  const [showActions, setShowActions] = useState(false);
  const isCurrentUser = member.user_id === currentUserId;

  const handleCopyToken = () => {
    if (member.invite_token) {
      navigator.clipboard.writeText(member.invite_token);
      alert('Token copied to clipboard');
    }
  };

  const handleCopyUrl = () => {
    const url = `${window.location.origin}/activate?token=${member.invite_token}`;
    navigator.clipboard.writeText(url);
    alert('Activation URL copied to clipboard');
  };

  return (
    <tr className="member-row" data-testid={`member-row-${member.id}`}>
      <td className="member-info">
        <div className="member-avatar">
          {member.display_name?.charAt(0)?.toUpperCase() || '?'}
        </div>
        <div className="member-details">
          <span className="member-name">
            {member.display_name}
            {isCurrentUser && <span className="you-badge">You</span>}
          </span>
          <span className="member-email">{member.email || 'No email'}</span>
        </div>
      </td>
      <td><RoleBadge role={member.role} /></td>
      <td><StatusBadge status={member.status} /></td>
      <td className="member-date">
        {new Date(member.created_at).toLocaleDateString()}
      </td>
      <td className="member-actions">
        {!isCurrentUser && (
          <div className="actions-dropdown">
            <button 
              className="actions-trigger"
              onClick={() => setShowActions(!showActions)}
              data-testid={`actions-btn-${member.id}`}
            >
              <MoreVertical size={18} />
            </button>
            {showActions && (
              <div className="actions-menu" data-testid={`actions-menu-${member.id}`}>
                {member.status === 'INVITED' && member.invite_token && (
                  <>
                    <button onClick={handleCopyUrl} data-testid="copy-url-btn">
                      <Copy size={14} /> Copy Activation URL
                    </button>
                  </>
                )}
                {member.status === 'PENDING' && (
                  <>
                    <button onClick={() => onAction('approve', member.id)} data-testid="approve-btn">
                      <CheckCircle size={14} /> Approve
                    </button>
                    <button onClick={() => onAction('reject', member.id)} className="danger" data-testid="reject-btn">
                      <XCircle size={14} /> Reject
                    </button>
                  </>
                )}
                {member.status === 'ACTIVE' && (
                  <>
                    <button onClick={() => onAction('change-role', member.id)} data-testid="change-role-btn">
                      <Shield size={14} /> Change Role
                    </button>
                    <button onClick={() => onAction('reset-password', member.id)} data-testid="reset-pwd-btn">
                      <Key size={14} /> Reset Password
                    </button>
                    <button onClick={() => onAction('suspend', member.id)} className="warning" data-testid="suspend-btn">
                      <Pause size={14} /> Suspend
                    </button>
                    <button onClick={() => onAction('remove', member.id)} className="danger" data-testid="remove-btn">
                      <UserX size={14} /> Remove
                    </button>
                  </>
                )}
                {member.status === 'SUSPENDED' && (
                  <>
                    <button onClick={() => onAction('unsuspend', member.id)} data-testid="unsuspend-btn">
                      <Play size={14} /> Unsuspend
                    </button>
                    <button onClick={() => onAction('remove', member.id)} className="danger" data-testid="remove-btn">
                      <UserX size={14} /> Remove
                    </button>
                  </>
                )}
                {member.status === 'ACTIVE' && member.role !== 'SYSTEM_ADMIN' && (
                  <button onClick={() => onAction('archive', member.id)} className="danger" data-testid="archive-btn">
                    <Archive size={14} /> Archive User
                  </button>
                )}
              </div>
            )}
          </div>
        )}
      </td>
    </tr>
  );
};

// Invite modal component
const InviteModal = ({ onClose, onInvite }) => {
  const [displayName, setDisplayName] = useState('');
  const [email, setEmail] = useState('');
  const [role, setRole] = useState('PARTNER_VIEW');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);

  const roles = [
    { value: 'SYSTEM_ADMIN', label: 'System Admin', desc: 'Full control over workspace' },
    { value: 'LABEL_ADMIN', label: 'Label Admin', desc: 'Admin without billing' },
    { value: 'OPS_MANAGER', label: 'Ops Manager', desc: 'Operations management' },
    { value: 'CREATIVE_USER', label: 'Creative User', desc: 'Tasks and planning' },
    { value: 'ARTIST_USER', label: 'Artist User', desc: 'Limited access' },
    { value: 'FINANCE_RESTRICT', label: 'Finance', desc: 'Finance documents only' },
    { value: 'PARTNER_VIEW', label: 'Partner View', desc: 'Read-only access' }
  ];

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!displayName.trim()) return;
    
    setLoading(true);
    try {
      const res = await onInvite({ 
        display_name: displayName, 
        email: email || null, 
        role 
      });
      setResult(res);
    } catch (err) {
      alert(err.message);
    } finally {
      setLoading(false);
    }
  };

  if (result) {
    return (
      <div className="modal-overlay" data-testid="invite-result-modal">
        <div className="modal-content invite-result">
          <h3><CheckCircle size={24} className="success-icon" /> Invitation Created</h3>
          <p>Share this activation URL with <strong>{result.display_name}</strong>:</p>
          <div className="url-box">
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
          <p className="note">No email will be sent. Share this URL manually.</p>
          <div className="modal-actions">
            <button onClick={onClose} className="btn-primary" data-testid="close-result-btn">
              Done
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="modal-overlay" data-testid="invite-modal">
      <div className="modal-content">
        <h3><UserPlus size={24} /> Invite Member</h3>
        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label>Display Name *</label>
            <input
              type="text"
              value={displayName}
              onChange={(e) => setDisplayName(e.target.value)}
              placeholder="John Doe"
              required
              data-testid="invite-name-input"
            />
          </div>
          <div className="form-group">
            <label>Email (optional)</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="john@example.com"
              data-testid="invite-email-input"
            />
          </div>
          <div className="form-group">
            <label>Role</label>
            <select 
              value={role} 
              onChange={(e) => setRole(e.target.value)}
              data-testid="invite-role-select"
            >
              {roles.map(r => (
                <option key={r.value} value={r.value}>
                  {r.label} - {r.desc}
                </option>
              ))}
            </select>
          </div>
          <div className="modal-actions">
            <button type="button" onClick={onClose} className="btn-secondary" data-testid="cancel-invite-btn">
              Cancel
            </button>
            <button type="submit" disabled={loading} className="btn-primary" data-testid="send-invite-btn">
              {loading ? 'Creating...' : 'Create Invitation'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

// Change role modal
const ChangeRoleModal = ({ member, onClose, onChangeRole }) => {
  const [role, setRole] = useState(member.role);
  const [loading, setLoading] = useState(false);

  const roles = [
    { value: 'SYSTEM_ADMIN', label: 'System Admin' },
    { value: 'LABEL_ADMIN', label: 'Label Admin' },
    { value: 'OPS_MANAGER', label: 'Ops Manager' },
    { value: 'CREATIVE_USER', label: 'Creative User' },
    { value: 'ARTIST_USER', label: 'Artist User' },
    { value: 'FINANCE_RESTRICT', label: 'Finance' },
    { value: 'PARTNER_VIEW', label: 'Partner View' }
  ];

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      await onChangeRole(member.id, role);
      onClose();
    } catch (err) {
      alert(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="modal-overlay" data-testid="change-role-modal">
      <div className="modal-content">
        <h3><Shield size={24} /> Change Role</h3>
        <p>Change role for <strong>{member.display_name}</strong></p>
        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label>New Role</label>
            <select 
              value={role} 
              onChange={(e) => setRole(e.target.value)}
              data-testid="new-role-select"
            >
              {roles.map(r => (
                <option key={r.value} value={r.value}>{r.label}</option>
              ))}
            </select>
          </div>
          <div className="modal-actions">
            <button type="button" onClick={onClose} className="btn-secondary">Cancel</button>
            <button type="submit" disabled={loading} className="btn-primary">
              {loading ? 'Saving...' : 'Save'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

// Main component
export const WorkspaceMembersPage = () => {
  const { user, token } = useAuth();
  const { t } = useI18n();
  const [members, setMembers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('ACTIVE');
  const [showInviteModal, setShowInviteModal] = useState(false);
  const [changeRoleMember, setChangeRoleMember] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');

  const workspaceId = user?.tenant_id;

  const fetchMembers = useCallback(async () => {
    if (!workspaceId || !token) return;
    
    setLoading(true);
    try {
      const res = await fetch(`${API_URL}/api/workspaces/${workspaceId}/members`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      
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

  const handleInvite = async (data) => {
    const res = await fetch(`${API_URL}/api/workspaces/${workspaceId}/invite`, {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${token}`,
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(data)
    });

    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Failed to create invitation');
    }

    const result = await res.json();
    fetchMembers();
    return result;
  };

  const handleAction = async (action, memberId) => {
    if (action === 'change-role') {
      const member = members.find(m => m.id === memberId);
      setChangeRoleMember(member);
      return;
    }

    const confirmActions = ['suspend', 'remove', 'archive', 'reject'];
    if (confirmActions.includes(action)) {
      const actionLabels = {
        suspend: 'suspend this member',
        remove: 'remove this member',
        archive: 'archive this user (cannot be undone)',
        reject: 'reject this access request'
      };
      if (!window.confirm(`Are you sure you want to ${actionLabels[action]}?`)) {
        return;
      }
    }

    try {
      const res = await fetch(`${API_URL}/api/admin/memberships/${memberId}/${action}`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        }
      });

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || `Failed to ${action}`);
      }

      const result = await res.json();
      
      // Show reset URL if password reset
      if (action === 'reset-password' && result.reset_url) {
        alert(`Password reset URL:\n\n${result.reset_url}\n\nShare this with the user.`);
      }

      fetchMembers();
    } catch (err) {
      alert(err.message);
    }
  };

  const handleChangeRole = async (memberId, newRole) => {
    const res = await fetch(`${API_URL}/api/admin/memberships/${memberId}/change-role`, {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${token}`,
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({ role: newRole })
    });

    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Failed to change role');
    }

    fetchMembers();
  };

  // Filter members by tab and search
  const filteredMembers = members.filter(m => {
    const matchesTab = activeTab === 'ALL' || m.status === activeTab;
    const matchesSearch = !searchQuery || 
      m.display_name?.toLowerCase().includes(searchQuery.toLowerCase()) ||
      m.email?.toLowerCase().includes(searchQuery.toLowerCase());
    return matchesTab && matchesSearch;
  });

  // Count by status
  const statusCounts = {
    ALL: members.length,
    ACTIVE: members.filter(m => m.status === 'ACTIVE').length,
    INVITED: members.filter(m => m.status === 'INVITED').length,
    PENDING: members.filter(m => m.status === 'PENDING').length,
    SUSPENDED: members.filter(m => m.status === 'SUSPENDED').length
  };

  return (
    <div className="workspace-members-page" data-testid="workspace-members-page">
      <div className="members-header">
        <div className="header-left">
          <h1><Users size={28} /> {t('admin.users') || 'Members'}</h1>
          <p className="subtitle">Manage workspace memberships and access</p>
        </div>
        <div className="header-actions">
          <button 
            className="btn-refresh" 
            onClick={fetchMembers}
            data-testid="refresh-members-btn"
          >
            <RefreshCw size={18} />
          </button>
          <button 
            className="btn-primary"
            onClick={() => setShowInviteModal(true)}
            data-testid="invite-member-btn"
          >
            <UserPlus size={18} /> Invite Member
          </button>
        </div>
      </div>

      <div className="members-tabs">
        {['ALL', 'ACTIVE', 'INVITED', 'PENDING', 'SUSPENDED'].map(tab => (
          <button
            key={tab}
            className={`tab-btn ${activeTab === tab ? 'active' : ''}`}
            onClick={() => setActiveTab(tab)}
            data-testid={`tab-${tab.toLowerCase()}`}
          >
            {tab === 'ALL' ? 'All' : tab.charAt(0) + tab.slice(1).toLowerCase()}
            <span className="tab-count">{statusCounts[tab]}</span>
          </button>
        ))}
      </div>

      <div className="members-search">
        <Search size={18} />
        <input
          type="text"
          placeholder="Search by name or email..."
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          data-testid="search-members-input"
        />
      </div>

      {loading ? (
        <div className="loading-state">
          <RefreshCw size={24} className="spin" />
          <p>Loading members...</p>
        </div>
      ) : filteredMembers.length === 0 ? (
        <div className="empty-state" data-testid="empty-members">
          <Users size={48} />
          <h3>No members found</h3>
          <p>
            {activeTab === 'PENDING' 
              ? 'No pending access requests'
              : activeTab === 'INVITED'
              ? 'No pending invitations'
              : 'Invite your first team member'}
          </p>
          {activeTab !== 'PENDING' && (
            <button 
              className="btn-primary"
              onClick={() => setShowInviteModal(true)}
            >
              <UserPlus size={18} /> Invite Member
            </button>
          )}
        </div>
      ) : (
        <div className="members-table-container">
          <table className="members-table" data-testid="members-table">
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
                <MemberRow
                  key={member.id}
                  member={member}
                  onAction={handleAction}
                  currentUserId={user?.id}
                />
              ))}
            </tbody>
          </table>
        </div>
      )}

      {showInviteModal && (
        <InviteModal
          onClose={() => setShowInviteModal(false)}
          onInvite={handleInvite}
        />
      )}

      {changeRoleMember && (
        <ChangeRoleModal
          member={changeRoleMember}
          onClose={() => setChangeRoleMember(null)}
          onChangeRole={handleChangeRole}
        />
      )}
    </div>
  );
};

export default WorkspaceMembersPage;
