// Unassigned User Screen for LabelOS
// Shows when user has no workspace assigned
// Enterprise-style: admin controls all access

import { useState } from 'react';
import { useAuth } from './Auth';
import { useNavigate } from 'react-router-dom';
import { Building2, Mail, User, ArrowRight, Clock, CheckCircle, XCircle, LogOut } from 'lucide-react';
import './UnassignedUser.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

export const UnassignedUserScreen = ({ userStatus }) => {
  const { logout, token } = useAuth();
  const navigate = useNavigate();
  const [showRequestForm, setShowRequestForm] = useState(false);
  const [workspaceName, setWorkspaceName] = useState('');
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');

  // Check if user has pending invitations
  const hasPendingInvitation = userStatus?.has_pending_invitation;
  const pendingInvitations = userStatus?.pending_invitations || [];

  const handleRequestAccess = async (e) => {
    e.preventDefault();
    if (!workspaceName.trim()) return;

    setLoading(true);
    setError('');

    try {
      const res = await fetch(`${API_URL}/api/enterprise/request-access`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...(token && { 'Authorization': `Bearer ${token}` })
        },
        body: JSON.stringify({
          name: userStatus?.name || 'User',
          email: userStatus?.email,
          workspace_name: workspaceName,
          message: message || null
        })
      });

      const data = await res.json();

      if (!res.ok) {
        throw new Error(data.detail || 'Failed to submit request');
      }

      setResult(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  // If user has pending invitation, show that instead
  if (hasPendingInvitation && pendingInvitations.length > 0) {
    return (
      <div className="unassigned-screen" data-testid="pending-invitation-screen">
        <div className="unassigned-card">
          <div className="unassigned-icon pending">
            <Clock size={48} />
          </div>
          <h1>Pending Invitation</h1>
          <p>You have been invited to join a workspace.</p>
          
          <div className="invitation-list">
            {pendingInvitations.map((inv) => (
              <div key={inv.id} className="invitation-item">
                <div className="invitation-info">
                  <Building2 size={20} />
                  <div>
                    <strong>{inv.workspace_name}</strong>
                    <span className="role-label">Role: {inv.role}</span>
                  </div>
                </div>
                <a 
                  href={`/activate?token=${inv.activation_token || ''}`}
                  className="activate-link"
                >
                  Activate <ArrowRight size={16} />
                </a>
              </div>
            ))}
          </div>

          <p className="help-text">
            Click "Activate" to set your password and access the workspace.
          </p>

          <button onClick={handleLogout} className="logout-btn">
            <LogOut size={18} /> Sign Out
          </button>
        </div>
      </div>
    );
  }

  // Request submitted successfully
  if (result) {
    return (
      <div className="unassigned-screen" data-testid="request-submitted-screen">
        <div className="unassigned-card">
          <div className="unassigned-icon success">
            <CheckCircle size={48} />
          </div>
          <h1>Request Submitted</h1>
          <p>Your access request for <strong>{result.workspace_name}</strong> has been submitted.</p>
          <p className="help-text">An administrator will review your request and send you an activation link if approved.</p>
          
          <div className="action-buttons">
            <button onClick={() => setResult(null)} className="secondary-btn">
              Request Another Workspace
            </button>
            <button onClick={handleLogout} className="logout-btn">
              <LogOut size={18} /> Sign Out
            </button>
          </div>
        </div>
      </div>
    );
  }

  // Request form
  if (showRequestForm) {
    return (
      <div className="unassigned-screen" data-testid="request-form-screen">
        <div className="unassigned-card">
          <h1>Request Workspace Access</h1>
          <p>Enter the name of the workspace you want to join.</p>

          <form onSubmit={handleRequestAccess} className="request-form">
            {error && (
              <div className="error-message">
                <XCircle size={18} />
                {error}
              </div>
            )}

            <div className="form-group">
              <label>Workspace Name</label>
              <input
                type="text"
                value={workspaceName}
                onChange={(e) => setWorkspaceName(e.target.value)}
                placeholder="e.g., Factory Maker Studio"
                required
                data-testid="workspace-name-input"
              />
            </div>

            <div className="form-group">
              <label>Message (optional)</label>
              <textarea
                value={message}
                onChange={(e) => setMessage(e.target.value)}
                placeholder="Why do you need access?"
                rows={3}
                data-testid="request-message-input"
              />
            </div>

            <div className="action-buttons">
              <button 
                type="button" 
                onClick={() => setShowRequestForm(false)}
                className="secondary-btn"
              >
                Cancel
              </button>
              <button 
                type="submit" 
                disabled={loading}
                className="primary-btn"
                data-testid="submit-request-btn"
              >
                {loading ? 'Submitting...' : 'Submit Request'}
              </button>
            </div>
          </form>
        </div>
      </div>
    );
  }

  // Main unassigned screen
  return (
    <div className="unassigned-screen" data-testid="unassigned-screen">
      <div className="unassigned-card">
        <div className="unassigned-icon">
          <Building2 size={48} />
        </div>
        <h1>No Workspace Assigned</h1>
        <p>You are not currently assigned to any workspace.</p>
        <p className="help-text">
          Contact your administrator to get access, or request access to a workspace.
        </p>

        <div className="user-info">
          <div className="info-item">
            <User size={16} />
            <span>{userStatus?.name || 'User'}</span>
          </div>
          <div className="info-item">
            <Mail size={16} />
            <span>{userStatus?.email || 'No email'}</span>
          </div>
        </div>

        <div className="action-buttons">
          <button 
            onClick={() => setShowRequestForm(true)}
            className="primary-btn"
            data-testid="request-access-btn"
          >
            Request Access
          </button>
          <button onClick={handleLogout} className="logout-btn">
            <LogOut size={18} /> Sign Out
          </button>
        </div>
      </div>
    </div>
  );
};

export default UnassignedUserScreen;
