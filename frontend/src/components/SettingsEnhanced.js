// Enhanced Settings Page for LabelOS SaaS
import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { useAuth } from './Auth';
import {
  User, Shield, Bell, Users, Key, CreditCard, Database,
  ArrowLeft, Save, RefreshCw, Plus, Trash2, Copy, Check,
  Mail, Phone, Globe, AlertTriangle, Eye, EyeOff, LogOut
} from 'lucide-react';

const API = process.env.REACT_APP_BACKEND_URL;

// ============== SETTINGS TABS ==============
const TABS = [
  { id: 'profile', label: 'Profile', icon: User },
  { id: 'security', label: 'Security', icon: Shield },
  { id: 'notifications', label: 'Notifications', icon: Bell },
  { id: 'team', label: 'Team', icon: Users },
  { id: 'api-keys', label: 'API Keys', icon: Key },
  { id: 'billing', label: 'Subscription', icon: CreditCard },
  { id: 'data', label: 'Data & Privacy', icon: Database },
];

// ============== MAIN SETTINGS PAGE ==============
export const SettingsPageEnhanced = () => {
  const [activeTab, setActiveTab] = useState('profile');
  const navigate = useNavigate();

  return (
    <div className="settings-page-enhanced" data-testid="settings-page">
      <div className="settings-header">
        <button onClick={() => navigate(-1)} className="back-btn">
          <ArrowLeft size={18} />
        </button>
        <h1>Settings</h1>
      </div>

      <div className="settings-layout">
        <aside className="settings-sidebar">
          {TABS.map(tab => (
            <button
              key={tab.id}
              className={`settings-tab ${activeTab === tab.id ? 'active' : ''}`}
              onClick={() => setActiveTab(tab.id)}
              data-testid={`tab-${tab.id}`}
            >
              <tab.icon size={18} />
              <span>{tab.label}</span>
            </button>
          ))}
        </aside>

        <main className="settings-content">
          {activeTab === 'profile' && <ProfileTab />}
          {activeTab === 'security' && <SecurityTab />}
          {activeTab === 'notifications' && <NotificationsTab />}
          {activeTab === 'team' && <TeamTab />}
          {activeTab === 'api-keys' && <APIKeysTab />}
          {activeTab === 'billing' && <BillingTab />}
          {activeTab === 'data' && <DataTab />}
        </main>
      </div>
    </div>
  );
};

// ============== PROFILE TAB ==============
const ProfileTab = () => {
  const { user, refreshUser } = useAuth();
  const [formData, setFormData] = useState({
    name: '',
    company_name: '',
    phone: '',
    timezone: ''
  });
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    const fetchProfile = async () => {
      try {
        const res = await axios.get(`${API}/api/settings/profile`);
        setFormData({
          name: res.data.user?.name || '',
          company_name: res.data.tenant?.name || '',
          phone: res.data.user?.phone || '',
          timezone: res.data.user?.timezone || ''
        });
      } catch (err) {
        console.error('Failed to fetch profile:', err);
      }
    };
    fetchProfile();
  }, []);

  const handleSave = async () => {
    setSaving(true);
    try {
      await axios.patch(`${API}/api/settings/profile`, formData);
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
      refreshUser();
    } catch (err) {
      console.error('Failed to save:', err);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="settings-tab-content" data-testid="profile-tab">
      <h2>Profile Information</h2>
      <p className="tab-description">Update your personal and company information.</p>

      <div className="form-section">
        <div className="form-group">
          <label><User size={14} /> Full Name</label>
          <input
            type="text"
            value={formData.name}
            onChange={e => setFormData({...formData, name: e.target.value})}
            placeholder="Your name"
          />
        </div>

        <div className="form-group">
          <label><Globe size={14} /> Company Name</label>
          <input
            type="text"
            value={formData.company_name}
            onChange={e => setFormData({...formData, company_name: e.target.value})}
            placeholder="Your company"
          />
        </div>

        <div className="form-group">
          <label><Mail size={14} /> Email</label>
          <input
            type="email"
            value={user?.email || ''}
            disabled
            className="disabled"
          />
          <span className="input-hint">Contact support to change email</span>
        </div>

        <div className="form-group">
          <label><Phone size={14} /> Phone</label>
          <input
            type="tel"
            value={formData.phone}
            onChange={e => setFormData({...formData, phone: e.target.value})}
            placeholder="+1 234 567 8900"
          />
        </div>
      </div>

      <div className="form-actions">
        <button onClick={handleSave} className="cyber-btn primary" disabled={saving}>
          {saving ? <RefreshCw size={16} className="spin" /> : saved ? <Check size={16} /> : <Save size={16} />}
          {saving ? 'Saving...' : saved ? 'Saved!' : 'Save Changes'}
        </button>
      </div>
    </div>
  );
};

// ============== SECURITY TAB ==============
const SecurityTab = () => {
  const { logout } = useAuth();
  const navigate = useNavigate();
  const [security, setSecurity] = useState(null);
  const [sessions, setSessions] = useState([]);
  const [passwords, setPasswords] = useState({ current: '', new: '', confirm: '' });
  const [showPasswords, setShowPasswords] = useState(false);
  const [loading, setLoading] = useState(true);

  const fetchSecurity = useCallback(async () => {
    try {
      const [secRes, sessRes] = await Promise.all([
        axios.get(`${API}/api/settings/security`),
        axios.get(`${API}/api/auth/sessions`)
      ]);
      setSecurity(secRes.data);
      setSessions(sessRes.data);
    } catch (err) {
      console.error('Failed to fetch security:', err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchSecurity();
  }, [fetchSecurity]);

  const handleChangePassword = async () => {
    if (passwords.new !== passwords.confirm) {
      alert('Passwords do not match');
      return;
    }
    try {
      await axios.put(`${API}/api/auth/password`, {
        current_password: passwords.current,
        new_password: passwords.new
      });
      alert('Password changed successfully');
      setPasswords({ current: '', new: '', confirm: '' });
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to change password');
    }
  };

  const handleRevokeSession = async (sessionId) => {
    try {
      await axios.delete(`${API}/api/auth/sessions/${sessionId}`);
      fetchSecurity();
    } catch (err) {
      console.error('Failed to revoke session:', err);
    }
  };

  const handleLogoutAll = async () => {
    if (window.confirm('This will log you out from all devices. Continue?')) {
      try {
        await axios.post(`${API}/api/auth/logout-all`);
        logout();
        navigate('/login');
      } catch (err) {
        console.error('Failed to logout all:', err);
      }
    }
  };

  if (loading) {
    return <div className="loading-container"><div className="cyber-loader"></div></div>;
  }

  return (
    <div className="settings-tab-content" data-testid="security-tab">
      <h2>Security Settings</h2>
      <p className="tab-description">Manage your password and active sessions.</p>

      {/* Password Change */}
      <div className="form-section">
        <h3>Change Password</h3>
        <div className="form-group">
          <label>Current Password</label>
          <div className="password-input">
            <input
              type={showPasswords ? 'text' : 'password'}
              value={passwords.current}
              onChange={e => setPasswords({...passwords, current: e.target.value})}
              placeholder="••••••••"
            />
            <button type="button" onClick={() => setShowPasswords(!showPasswords)} className="toggle-password">
              {showPasswords ? <EyeOff size={16} /> : <Eye size={16} />}
            </button>
          </div>
        </div>
        <div className="form-group">
          <label>New Password</label>
          <input
            type={showPasswords ? 'text' : 'password'}
            value={passwords.new}
            onChange={e => setPasswords({...passwords, new: e.target.value})}
            placeholder="Min. 8 characters"
          />
        </div>
        <div className="form-group">
          <label>Confirm New Password</label>
          <input
            type={showPasswords ? 'text' : 'password'}
            value={passwords.confirm}
            onChange={e => setPasswords({...passwords, confirm: e.target.value})}
            placeholder="Confirm password"
          />
        </div>
        <button onClick={handleChangePassword} className="cyber-btn primary">
          Update Password
        </button>
      </div>

      {/* Active Sessions */}
      <div className="form-section">
        <div className="section-header">
          <h3>Active Sessions ({sessions.length})</h3>
          <button onClick={handleLogoutAll} className="cyber-btn danger small">
            <LogOut size={14} /> Logout All Devices
          </button>
        </div>
        <div className="sessions-list">
          {sessions.map(session => (
            <div key={session.session_id} className={`session-item ${session.is_current ? 'current' : ''}`}>
              <div className="session-info">
                <span className="session-device">{session.device}</span>
                <span className="session-ip">{session.ip_address}</span>
                <span className="session-time">
                  {session.is_current ? 'Current session' : `Last active: ${new Date(session.last_active).toLocaleString()}`}
                </span>
              </div>
              {!session.is_current && (
                <button 
                  onClick={() => handleRevokeSession(session.session_id)}
                  className="cyber-btn danger small"
                >
                  Revoke
                </button>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

// ============== NOTIFICATIONS TAB ==============
const NotificationsTab = () => {
  const [settings, setSettings] = useState({
    email_notifications: true,
    marketing_emails: false,
    weekly_digest: true
  });
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    axios.get(`${API}/api/settings/notifications`)
      .then(res => setSettings(res.data))
      .catch(console.error);
  }, []);

  const handleSave = async () => {
    setSaving(true);
    try {
      await axios.patch(`${API}/api/settings/notifications`, settings);
    } catch (err) {
      console.error('Failed to save:', err);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="settings-tab-content" data-testid="notifications-tab">
      <h2>Notification Preferences</h2>
      <p className="tab-description">Choose how you want to receive notifications.</p>

      <div className="form-section">
        <div className="toggle-group">
          <div className="toggle-item">
            <div>
              <h4>Email Notifications</h4>
              <p>Receive important updates about your account</p>
            </div>
            <label className="toggle-switch">
              <input
                type="checkbox"
                checked={settings.email_notifications}
                onChange={e => setSettings({...settings, email_notifications: e.target.checked})}
              />
              <span className="toggle-slider"></span>
            </label>
          </div>

          <div className="toggle-item">
            <div>
              <h4>Marketing Emails</h4>
              <p>Receive news and promotional content</p>
            </div>
            <label className="toggle-switch">
              <input
                type="checkbox"
                checked={settings.marketing_emails}
                onChange={e => setSettings({...settings, marketing_emails: e.target.checked})}
              />
              <span className="toggle-slider"></span>
            </label>
          </div>

          <div className="toggle-item">
            <div>
              <h4>Weekly Digest</h4>
              <p>Get a summary of your activity every week</p>
            </div>
            <label className="toggle-switch">
              <input
                type="checkbox"
                checked={settings.weekly_digest}
                onChange={e => setSettings({...settings, weekly_digest: e.target.checked})}
              />
              <span className="toggle-slider"></span>
            </label>
          </div>
        </div>
      </div>

      <div className="form-actions">
        <button onClick={handleSave} className="cyber-btn primary" disabled={saving}>
          {saving ? 'Saving...' : 'Save Preferences'}
        </button>
      </div>
    </div>
  );
};

// ============== TEAM TAB ==============
const TeamTab = () => {
  const [team, setTeam] = useState({ members: [], pending_invitations: [] });
  const [inviteEmail, setInviteEmail] = useState('');
  const [inviteRole, setInviteRole] = useState('user');
  const [loading, setLoading] = useState(true);
  const { user } = useAuth();

  const fetchTeam = useCallback(async () => {
    try {
      const res = await axios.get(`${API}/api/settings/team`);
      setTeam(res.data);
    } catch (err) {
      console.error('Failed to fetch team:', err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchTeam();
  }, [fetchTeam]);

  const handleInvite = async () => {
    if (!inviteEmail) return;
    try {
      await axios.post(`${API}/api/settings/team/invite`, {
        email: inviteEmail,
        role: inviteRole
      });
      setInviteEmail('');
      fetchTeam();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to send invite');
    }
  };

  const handleRemove = async (userId) => {
    if (window.confirm('Remove this team member?')) {
      try {
        await axios.delete(`${API}/api/settings/team/${userId}`);
        fetchTeam();
      } catch (err) {
        alert(err.response?.data?.detail || 'Failed to remove member');
      }
    }
  };

  const handleCancelInvite = async (invitationId) => {
    try {
      await axios.delete(`${API}/api/settings/team/invite/${invitationId}`);
      fetchTeam();
    } catch (err) {
      console.error('Failed to cancel invite:', err);
    }
  };

  const isAdmin = user?.role === 'admin' || user?.role === 'super_admin';

  if (loading) {
    return <div className="loading-container"><div className="cyber-loader"></div></div>;
  }

  return (
    <div className="settings-tab-content" data-testid="team-tab">
      <h2>Team Management</h2>
      <p className="tab-description">Manage your team members and their roles.</p>

      {isAdmin && (
        <div className="form-section invite-section">
          <h3>Invite Team Member</h3>
          <div className="invite-form">
            <input
              type="email"
              value={inviteEmail}
              onChange={e => setInviteEmail(e.target.value)}
              placeholder="colleague@company.com"
            />
            <select value={inviteRole} onChange={e => setInviteRole(e.target.value)}>
              <option value="viewer">Viewer</option>
              <option value="user">User</option>
              <option value="admin">Admin</option>
            </select>
            <button onClick={handleInvite} className="cyber-btn primary">
              <Plus size={16} /> Invite
            </button>
          </div>
        </div>
      )}

      {/* Pending Invitations */}
      {team.pending_invitations.length > 0 && (
        <div className="form-section">
          <h3>Pending Invitations</h3>
          <div className="team-list">
            {team.pending_invitations.map(inv => (
              <div key={inv.id} className="team-member pending">
                <div className="member-info">
                  <span className="member-email">{inv.email}</span>
                  <span className="member-role">{inv.role}</span>
                  <span className="pending-badge">Pending</span>
                </div>
                {isAdmin && (
                  <button onClick={() => handleCancelInvite(inv.id)} className="cyber-btn danger small">
                    Cancel
                  </button>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Team Members */}
      <div className="form-section">
        <h3>Team Members ({team.members.length})</h3>
        <div className="team-list">
          {team.members.map(member => (
            <div key={member.id} className="team-member">
              <div className="member-avatar">
                {member.name.split(' ').map(n => n[0]).join('').toUpperCase().slice(0, 2)}
              </div>
              <div className="member-info">
                <span className="member-name">{member.name}</span>
                <span className="member-email">{member.email}</span>
              </div>
              <span className={`role-badge ${member.role}`}>{member.role}</span>
              {isAdmin && member.id !== user?.id && (
                <button onClick={() => handleRemove(member.id)} className="cyber-btn danger small">
                  <Trash2 size={14} />
                </button>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

// ============== API KEYS TAB ==============
const APIKeysTab = () => {
  const [keys, setKeys] = useState([]);
  const [newKeyName, setNewKeyName] = useState('');
  const [newKey, setNewKey] = useState(null);
  const [loading, setLoading] = useState(true);
  const [copied, setCopied] = useState(false);

  const fetchKeys = useCallback(async () => {
    try {
      const res = await axios.get(`${API}/api/settings/api-keys`);
      setKeys(res.data);
    } catch (err) {
      console.error('Failed to fetch keys:', err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchKeys();
  }, [fetchKeys]);

  const handleCreate = async () => {
    if (!newKeyName) return;
    try {
      const res = await axios.post(`${API}/api/settings/api-keys`, {
        name: newKeyName,
        permissions: ['read', 'write']
      });
      setNewKey(res.data);
      setNewKeyName('');
      fetchKeys();
    } catch (err) {
      console.error('Failed to create key:', err);
    }
  };

  const handleRevoke = async (keyId) => {
    if (window.confirm('Revoke this API key?')) {
      try {
        await axios.delete(`${API}/api/settings/api-keys/${keyId}`);
        fetchKeys();
      } catch (err) {
        console.error('Failed to revoke key:', err);
      }
    }
  };

  const copyKey = () => {
    if (newKey?.key) {
      navigator.clipboard.writeText(newKey.key);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  if (loading) {
    return <div className="loading-container"><div className="cyber-loader"></div></div>;
  }

  return (
    <div className="settings-tab-content" data-testid="api-keys-tab">
      <h2>API Keys</h2>
      <p className="tab-description">Create and manage API keys for programmatic access.</p>

      {/* New Key Created */}
      {newKey && (
        <div className="new-key-banner">
          <div className="key-warning">
            <AlertTriangle size={18} />
            <span>Save this key now - it won't be shown again!</span>
          </div>
          <div className="key-display">
            <code>{newKey.key}</code>
            <button onClick={copyKey} className="copy-btn">
              {copied ? <Check size={16} /> : <Copy size={16} />}
            </button>
          </div>
          <button onClick={() => setNewKey(null)} className="cyber-btn secondary small">
            Done
          </button>
        </div>
      )}

      {/* Create New Key */}
      <div className="form-section">
        <h3>Create New Key</h3>
        <div className="create-key-form">
          <input
            type="text"
            value={newKeyName}
            onChange={e => setNewKeyName(e.target.value)}
            placeholder="Key name (e.g., Production API)"
          />
          <button onClick={handleCreate} className="cyber-btn primary">
            <Plus size={16} /> Generate Key
          </button>
        </div>
      </div>

      {/* Existing Keys */}
      <div className="form-section">
        <h3>Your API Keys</h3>
        {keys.length === 0 ? (
          <p className="empty-message">No API keys created yet.</p>
        ) : (
          <div className="keys-list">
            {keys.map(key => (
              <div key={key.id} className="key-item">
                <div className="key-info">
                  <span className="key-name">{key.name}</span>
                  <code className="key-preview">{key.key_preview}</code>
                  <span className="key-date">
                    Created: {new Date(key.created_at).toLocaleDateString()}
                  </span>
                </div>
                <button onClick={() => handleRevoke(key.id)} className="cyber-btn danger small">
                  Revoke
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

// ============== BILLING TAB ==============
const BillingTab = () => {
  const navigate = useNavigate();
  return (
    <div className="settings-tab-content" data-testid="billing-tab">
      <h2>Subscription</h2>
      <p className="tab-description">Manage your subscription and billing.</p>
      <button onClick={() => navigate('/billing')} className="cyber-btn primary">
        <CreditCard size={16} /> Go to Billing Page
      </button>
    </div>
  );
};

// ============== DATA & PRIVACY TAB ==============
const DataTab = () => {
  const navigate = useNavigate();
  const { logout } = useAuth();
  const [exporting, setExporting] = useState(false);

  const handleExport = async () => {
    setExporting(true);
    try {
      const res = await axios.post(`${API}/api/settings/export-data`, {
        include_artists: true,
        include_projects: true,
        include_documents: true,
        format: 'json'
      });
      
      const blob = new Blob([JSON.stringify(res.data, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `labelos-export-${new Date().toISOString().split('T')[0]}.json`;
      a.click();
    } catch (err) {
      console.error('Export failed:', err);
    } finally {
      setExporting(false);
    }
  };

  const handleDeleteAccount = async () => {
    if (window.confirm('Are you sure you want to delete your account? This action cannot be undone.')) {
      if (window.confirm('This will permanently delete all your data. Type "DELETE" to confirm.')) {
        try {
          await axios.delete(`${API}/api/settings/delete-account?confirm=true`);
          logout();
          navigate('/login');
        } catch (err) {
          alert(err.response?.data?.detail || 'Failed to delete account');
        }
      }
    }
  };

  return (
    <div className="settings-tab-content" data-testid="data-tab">
      <h2>Data & Privacy</h2>
      <p className="tab-description">Export your data or delete your account.</p>

      <div className="form-section">
        <h3>Export Your Data</h3>
        <p>Download all your data in JSON format.</p>
        <button onClick={handleExport} className="cyber-btn secondary" disabled={exporting}>
          {exporting ? <RefreshCw size={16} className="spin" /> : <Database size={16} />}
          {exporting ? 'Exporting...' : 'Export All Data'}
        </button>
      </div>

      <div className="form-section">
        <h3>Legal Documents</h3>
        <div className="legal-links">
          <a href="/terms" target="_blank" rel="noopener noreferrer">Terms of Service</a>
          <a href="/privacy" target="_blank" rel="noopener noreferrer">Privacy Policy</a>
          <a href="/cookies" target="_blank" rel="noopener noreferrer">Cookie Policy</a>
        </div>
      </div>

      <div className="form-section danger-zone">
        <h3>Danger Zone</h3>
        <p>Permanently delete your account and all associated data.</p>
        <button onClick={handleDeleteAccount} className="cyber-btn danger">
          <Trash2 size={16} /> Delete Account
        </button>
      </div>
    </div>
  );
};

export default SettingsPageEnhanced;
