// Invite Accept Page for LabelOS
// Handles artist invitation acceptance
import React, { useState, useEffect } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import axios from 'axios';
import { useAuth } from './Auth';
import {
  Music, Lock, Eye, EyeOff, ArrowRight, AlertCircle, 
  CheckCircle2, User, Loader2
} from 'lucide-react';

const API = process.env.REACT_APP_BACKEND_URL;

export const InviteAcceptPage = () => {
  const [searchParams] = useSearchParams();
  const token = searchParams.get('token');
  
  const [inviteInfo, setInviteInfo] = useState(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  
  const [name, setName] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  
  const navigate = useNavigate();
  const { login } = useAuth();

  useEffect(() => {
    const validateToken = async () => {
      if (!token) {
        setError('Invalid invitation link');
        setLoading(false);
        return;
      }

      try {
        const res = await axios.get(`${API}/api/invite/validate/${token}`);
        setInviteInfo(res.data);
        setName(res.data.artist_name); // Pre-fill with artist name
      } catch (err) {
        setError(err.response?.data?.detail || 'Invalid or expired invitation');
      } finally {
        setLoading(false);
      }
    };

    validateToken();
  }, [token]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (password !== confirmPassword) {
      setError('Passwords do not match');
      return;
    }

    if (password.length < 8) {
      setError('Password must be at least 8 characters');
      return;
    }

    setSubmitting(true);

    try {
      const res = await axios.post(`${API}/api/invite/accept`, {
        token,
        name,
        password
      });

      // Store tokens
      localStorage.setItem('labelos_token', res.data.access_token);
      localStorage.setItem('labelos_refresh_token', res.data.refresh_token);
      
      // Set default auth header
      axios.defaults.headers.common['Authorization'] = `Bearer ${res.data.access_token}`;

      setSuccess('Account created! Redirecting to your dashboard...');
      
      // Redirect to artist dashboard
      setTimeout(() => {
        window.location.href = '/';
      }, 1500);
      
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to accept invitation');
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return (
      <div className="invite-page" data-testid="invite-loading">
        <div className="invite-container">
          <div className="invite-card">
            <div className="invite-loading">
              <Loader2 className="spin" size={32} />
              <p>Validating invitation...</p>
            </div>
          </div>
        </div>
      </div>
    );
  }

  if (error && !inviteInfo) {
    return (
      <div className="invite-page" data-testid="invite-error">
        <div className="invite-container">
          <div className="invite-card">
            <div className="invite-error-state">
              <AlertCircle size={48} />
              <h2>Invalid Invitation</h2>
              <p>{error}</p>
              <button 
                className="invite-btn secondary"
                onClick={() => navigate('/login')}
              >
                Go to Login
              </button>
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="invite-page" data-testid="invite-accept-page">
      <div className="invite-bg">
        <div className="invite-grid"></div>
      </div>

      <div className="invite-container">
        <div className="invite-card">
          {/* Header */}
          <div className="invite-header">
            <div className="invite-icon">
              <Music size={32} />
            </div>
            <h1>Join {inviteInfo?.workspace_name}</h1>
            <p>You've been invited to collaborate as an artist</p>
          </div>

          {/* Invite Info */}
          <div className="invite-info-box">
            <div className="info-row">
              <span className="label">Invited by</span>
              <span className="value">{inviteInfo?.inviter_name}</span>
            </div>
            <div className="info-row">
              <span className="label">Your email</span>
              <span className="value">{inviteInfo?.email}</span>
            </div>
            <div className="info-row">
              <span className="label">Artist name</span>
              <span className="value">{inviteInfo?.artist_name}</span>
            </div>
          </div>

          {error && (
            <div className="invite-error">
              <AlertCircle size={16} />
              <span>{error}</span>
            </div>
          )}

          {success && (
            <div className="invite-success">
              <CheckCircle2 size={16} />
              <span>{success}</span>
            </div>
          )}

          {/* Form */}
          <form onSubmit={handleSubmit} className="invite-form">
            <div className="form-group">
              <label>Your Name</label>
              <div className="input-wrapper">
                <User size={18} className="input-icon" />
                <input
                  type="text"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Enter your name"
                  required
                  data-testid="invite-name"
                />
              </div>
            </div>

            <div className="form-group">
              <label>Create Password</label>
              <div className="input-wrapper">
                <Lock size={18} className="input-icon" />
                <input
                  type={showPassword ? 'text' : 'password'}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Min. 8 characters"
                  required
                  data-testid="invite-password"
                />
                <button
                  type="button"
                  className="toggle-password"
                  onClick={() => setShowPassword(!showPassword)}
                >
                  {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                </button>
              </div>
            </div>

            <div className="form-group">
              <label>Confirm Password</label>
              <div className="input-wrapper">
                <Lock size={18} className="input-icon" />
                <input
                  type={showPassword ? 'text' : 'password'}
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  placeholder="Confirm your password"
                  required
                  data-testid="invite-confirm-password"
                />
              </div>
            </div>

            <button
              type="submit"
              className="invite-btn primary"
              disabled={submitting}
              data-testid="invite-submit"
            >
              {submitting ? (
                <>
                  <Loader2 className="spin" size={18} />
                  Creating Account...
                </>
              ) : (
                <>
                  Join Workspace
                  <ArrowRight size={18} />
                </>
              )}
            </button>
          </form>

          <p className="invite-terms">
            By joining, you agree to our <a href="/terms">Terms of Service</a> and <a href="/privacy">Privacy Policy</a>
          </p>
        </div>
      </div>
    </div>
  );
};

export default InviteAcceptPage;
