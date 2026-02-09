// Account Activation Page for LabelOS
// Handles invite token activation without email dependency

import { useState, useEffect } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useAuth } from './Auth';
import { Shield, Eye, EyeOff, CheckCircle, XCircle, AlertCircle } from 'lucide-react';
import './ActivateAccount.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

export const ActivateAccountPage = () => {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const { login } = useAuth();
  
  const token = searchParams.get('token');
  
  const [password, setPassword] = useState('');
  const [passwordConfirm, setPasswordConfirm] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState(false);

  // Password requirements
  const requirements = [
    { label: 'At least 10 characters', test: (p) => p.length >= 10 },
    { label: 'One uppercase letter', test: (p) => /[A-Z]/.test(p) },
    { label: 'One lowercase letter', test: (p) => /[a-z]/.test(p) },
    { label: 'One number', test: (p) => /[0-9]/.test(p) },
    { label: 'One special character (!@#$%^&*)', test: (p) => /[!@#$%^&*()_+\-=\[\]{}|;:,.<>?]/.test(p) }
  ];

  const allRequirementsMet = requirements.every(r => r.test(password));
  const passwordsMatch = password === passwordConfirm && passwordConfirm.length > 0;

  useEffect(() => {
    if (!token) {
      setError('Invalid activation link. No token provided.');
    }
  }, [token]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (!allRequirementsMet) {
      setError('Password does not meet all requirements');
      return;
    }

    if (!passwordsMatch) {
      setError('Passwords do not match');
      return;
    }

    setLoading(true);
    try {
      const res = await fetch(`${API_URL}/api/workspaces/activate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          token,
          password,
          password_confirm: passwordConfirm
        })
      });

      const data = await res.json();

      if (!res.ok) {
        throw new Error(data.detail || 'Activation failed');
      }

      // Success - log the user in
      setSuccess(true);
      
      // Store tokens
      if (data.access_token && data.user) {
        localStorage.setItem('token', data.access_token);
        localStorage.setItem('refresh_token', data.refresh_token);
        localStorage.setItem('user', JSON.stringify(data.user));
        
        // Redirect after short delay
        setTimeout(() => {
          window.location.href = '/';
        }, 2000);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  if (success) {
    return (
      <div className="activate-page" data-testid="activate-success">
        <div className="activate-card success">
          <div className="success-icon">
            <CheckCircle size={64} />
          </div>
          <h1>Account Activated!</h1>
          <p>Welcome to LabelOS. Redirecting you to the dashboard...</p>
        </div>
      </div>
    );
  }

  if (!token) {
    return (
      <div className="activate-page" data-testid="activate-error">
        <div className="activate-card error">
          <div className="error-icon">
            <XCircle size={64} />
          </div>
          <h1>Invalid Link</h1>
          <p>This activation link is invalid or has expired.</p>
          <p>Please contact your workspace administrator for a new invitation.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="activate-page" data-testid="activate-page">
      <div className="activate-card">
        <div className="activate-header">
          <div className="logo">
            <Shield size={32} />
          </div>
          <h1>Activate Your Account</h1>
          <p>Create a secure password to complete your account setup</p>
        </div>

        <form onSubmit={handleSubmit} className="activate-form">
          {error && (
            <div className="error-message" data-testid="error-message">
              <AlertCircle size={18} />
              {error}
            </div>
          )}

          <div className="form-group">
            <label>Password</label>
            <div className="password-input">
              <input
                type={showPassword ? 'text' : 'password'}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Enter your password"
                required
                data-testid="password-input"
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

          <div className="password-requirements">
            {requirements.map((req, i) => (
              <div 
                key={i} 
                className={`requirement ${req.test(password) ? 'met' : ''}`}
                data-testid={`req-${i}`}
              >
                {req.test(password) ? <CheckCircle size={14} /> : <XCircle size={14} />}
                {req.label}
              </div>
            ))}
          </div>

          <div className="form-group">
            <label>Confirm Password</label>
            <div className="password-input">
              <input
                type={showPassword ? 'text' : 'password'}
                value={passwordConfirm}
                onChange={(e) => setPasswordConfirm(e.target.value)}
                placeholder="Confirm your password"
                required
                data-testid="password-confirm-input"
              />
            </div>
            {passwordConfirm && (
              <div className={`match-indicator ${passwordsMatch ? 'match' : 'no-match'}`}>
                {passwordsMatch ? (
                  <><CheckCircle size={14} /> Passwords match</>
                ) : (
                  <><XCircle size={14} /> Passwords do not match</>
                )}
              </div>
            )}
          </div>

          <button
            type="submit"
            className="activate-btn"
            disabled={loading || !allRequirementsMet || !passwordsMatch}
            data-testid="activate-btn"
          >
            {loading ? 'Activating...' : 'Activate Account'}
          </button>
        </form>

        <div className="activate-footer">
          <p>Already have an account? <a href="/login">Sign in</a></p>
        </div>
      </div>
    </div>
  );
};

export default ActivateAccountPage;
