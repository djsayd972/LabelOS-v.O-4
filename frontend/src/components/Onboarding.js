// Onboarding Wizard for LabelOS SaaS
// Guides new users through workspace setup
import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { useAuth } from './Auth';
import {
  Building2, Music, FolderKanban, Users, CheckCircle2,
  ArrowRight, ArrowLeft, Sparkles, Loader2, AlertCircle, SkipForward
} from 'lucide-react';

const API = process.env.REACT_APP_BACKEND_URL;

// ============== STEP DEFINITIONS ==============
const STEPS = [
  {
    id: 1,
    title: 'Welcome to LabelOS',
    subtitle: 'Your workspace is ready',
    icon: Building2,
    description: "Let's set up your label management hub in just a few steps."
  },
  {
    id: 2,
    title: 'Add Your First Artist',
    subtitle: 'Start building your roster',
    icon: Music,
    description: 'Add an artist to your workspace or use our demo data to explore.'
  },
  {
    id: 3,
    title: 'Create a Project',
    subtitle: 'Plan your releases',
    icon: FolderKanban,
    description: 'Create an album, EP, or single project to organize your work.'
  },
  {
    id: 4,
    title: 'Invite Your Team',
    subtitle: 'Collaborate together',
    icon: Users,
    description: 'Invite team members or skip this for now - you can always add people later.'
  },
  {
    id: 5,
    title: 'You\'re All Set!',
    subtitle: 'Start managing your label',
    icon: CheckCircle2,
    description: 'Your workspace is ready. Explore LabelOS and build your music empire.'
  }
];

// ============== MAIN ONBOARDING COMPONENT ==============
export const OnboardingWizard = () => {
  const [currentStep, setCurrentStep] = useState(1);
  const [progress, setProgress] = useState(null);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);
  const [error, setError] = useState('');
  const navigate = useNavigate();
  const { user, refreshUser } = useAuth();

  const fetchProgress = useCallback(async () => {
    try {
      const res = await axios.get(`${API}/api/workspace/onboarding`);
      setProgress(res.data);
      
      // If onboarding is completed, redirect to dashboard
      if (res.data.progress.onboarding_completed) {
        navigate('/', { replace: true });
        return;
      }
      
      // Set current step based on progress
      setCurrentStep(res.data.current_step);
    } catch (err) {
      console.error('Failed to fetch onboarding progress:', err);
      setError('Failed to load onboarding progress');
    } finally {
      setLoading(false);
    }
  }, [navigate]);

  useEffect(() => {
    fetchProgress();
  }, [fetchProgress]);

  const handleSeedDemo = async () => {
    setActionLoading(true);
    setError('');
    try {
      await axios.post(`${API}/api/workspace/onboarding/seed-demo`);
      await fetchProgress();
      setCurrentStep(4);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to create demo data');
    } finally {
      setActionLoading(false);
    }
  };

  const handleCompleteStep = async (step) => {
    setActionLoading(true);
    try {
      await axios.post(`${API}/api/workspace/onboarding/complete-step?step=${step}`);
      await fetchProgress();
      if (step < 5) {
        setCurrentStep(step + 1);
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to complete step');
    } finally {
      setActionLoading(false);
    }
  };

  const handleSkip = async () => {
    setActionLoading(true);
    try {
      await axios.post(`${API}/api/workspace/onboarding/skip`);
      navigate('/', { replace: true });
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to skip onboarding');
    } finally {
      setActionLoading(false);
    }
  };

  const handleFinish = async () => {
    setActionLoading(true);
    try {
      await axios.post(`${API}/api/workspace/onboarding/complete-step?step=5`);
      await refreshUser?.();
      navigate('/', { replace: true });
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to complete onboarding');
    } finally {
      setActionLoading(false);
    }
  };

  const handleCreateArtist = () => {
    // Navigate to artist creation and return to onboarding
    navigate('/artists/new?onboarding=true');
  };

  const handleCreateProject = () => {
    navigate('/projects/new?onboarding=true');
  };

  const handleInviteTeam = () => {
    // For now, mark as complete and continue
    handleCompleteStep(4);
  };

  if (loading) {
    return (
      <div className="onboarding-loading" data-testid="onboarding-loading">
        <div className="cyber-loader"></div>
        <span>Preparing your workspace...</span>
      </div>
    );
  }

  const step = STEPS[currentStep - 1];
  const StepIcon = step.icon;

  return (
    <div className="onboarding-wizard" data-testid="onboarding-wizard">
      {/* Background decoration */}
      <div className="onboarding-bg">
        <div className="onboarding-grid"></div>
      </div>

      {/* Progress indicator */}
      <div className="onboarding-progress">
        {STEPS.map((s, index) => (
          <div 
            key={s.id}
            className={`progress-step ${currentStep === s.id ? 'active' : ''} ${currentStep > s.id ? 'completed' : ''}`}
          >
            <div className="progress-dot">
              {currentStep > s.id ? <CheckCircle2 size={16} /> : (index + 1)}
            </div>
            {index < STEPS.length - 1 && <div className="progress-line" />}
          </div>
        ))}
      </div>

      {/* Main content */}
      <div className="onboarding-content">
        <div className="onboarding-card">
          <div className="onboarding-icon">
            <StepIcon size={48} />
          </div>

          <h1>{step.title}</h1>
          <p className="subtitle">{step.subtitle}</p>
          <p className="description">{step.description}</p>

          {error && (
            <div className="onboarding-error">
              <AlertCircle size={16} />
              <span>{error}</span>
            </div>
          )}

          {/* Step-specific content */}
          <div className="onboarding-actions">
            {currentStep === 1 && (
              <>
                <p className="workspace-info">
                  <Building2 size={18} />
                  <span>{progress?.workspace_name || 'Your Workspace'}</span>
                </p>
                <button 
                  className="onboarding-btn primary"
                  onClick={() => setCurrentStep(2)}
                  data-testid="onboarding-continue"
                >
                  Get Started <ArrowRight size={18} />
                </button>
              </>
            )}

            {currentStep === 2 && (
              <>
                {progress?.stats?.artists > 0 ? (
                  <div className="step-complete-notice">
                    <CheckCircle2 size={20} />
                    <span>You have {progress.stats.artists} artist(s) in your workspace</span>
                  </div>
                ) : (
                  <div className="action-buttons">
                    <button 
                      className="onboarding-btn secondary"
                      onClick={handleSeedDemo}
                      disabled={actionLoading}
                      data-testid="seed-demo-btn"
                    >
                      {actionLoading ? <Loader2 className="spin" size={18} /> : <Sparkles size={18} />}
                      Use Demo Data
                    </button>
                    <button 
                      className="onboarding-btn primary"
                      onClick={handleCreateArtist}
                      data-testid="create-artist-btn"
                    >
                      Add Artist <ArrowRight size={18} />
                    </button>
                  </div>
                )}
                <div className="nav-buttons">
                  <button className="onboarding-btn ghost" onClick={() => setCurrentStep(1)}>
                    <ArrowLeft size={18} /> Back
                  </button>
                  {progress?.stats?.artists > 0 && (
                    <button 
                      className="onboarding-btn primary"
                      onClick={() => handleCompleteStep(2)}
                      disabled={actionLoading}
                    >
                      Continue <ArrowRight size={18} />
                    </button>
                  )}
                </div>
              </>
            )}

            {currentStep === 3 && (
              <>
                {progress?.stats?.projects > 0 ? (
                  <div className="step-complete-notice">
                    <CheckCircle2 size={20} />
                    <span>You have {progress.stats.projects} project(s) in your workspace</span>
                  </div>
                ) : (
                  <button 
                    className="onboarding-btn primary"
                    onClick={handleCreateProject}
                    data-testid="create-project-btn"
                  >
                    Create Project <ArrowRight size={18} />
                  </button>
                )}
                <div className="nav-buttons">
                  <button className="onboarding-btn ghost" onClick={() => setCurrentStep(2)}>
                    <ArrowLeft size={18} /> Back
                  </button>
                  {progress?.stats?.projects > 0 && (
                    <button 
                      className="onboarding-btn primary"
                      onClick={() => handleCompleteStep(3)}
                      disabled={actionLoading}
                    >
                      Continue <ArrowRight size={18} />
                    </button>
                  )}
                </div>
              </>
            )}

            {currentStep === 4 && (
              <>
                <p className="team-info">
                  Team invitations are coming soon! For now, you can manage your label solo.
                </p>
                <div className="nav-buttons">
                  <button className="onboarding-btn ghost" onClick={() => setCurrentStep(3)}>
                    <ArrowLeft size={18} /> Back
                  </button>
                  <button 
                    className="onboarding-btn primary"
                    onClick={handleInviteTeam}
                    disabled={actionLoading}
                    data-testid="skip-invite-btn"
                  >
                    Continue <ArrowRight size={18} />
                  </button>
                </div>
              </>
            )}

            {currentStep === 5 && (
              <>
                <div className="completion-summary">
                  <div className="summary-item">
                    <Music size={18} />
                    <span>{progress?.stats?.artists || 0} Artists</span>
                  </div>
                  <div className="summary-item">
                    <FolderKanban size={18} />
                    <span>{progress?.stats?.projects || 0} Projects</span>
                  </div>
                  <div className="summary-item">
                    <Users size={18} />
                    <span>{progress?.stats?.team_members || 1} Team Members</span>
                  </div>
                </div>
                <button 
                  className="onboarding-btn primary large"
                  onClick={handleFinish}
                  disabled={actionLoading}
                  data-testid="finish-onboarding-btn"
                >
                  {actionLoading ? <Loader2 className="spin" size={18} /> : <CheckCircle2 size={18} />}
                  Go to Dashboard
                </button>
              </>
            )}
          </div>

          {/* Skip option (available from step 4) */}
          {currentStep >= 3 && currentStep < 5 && (
            <button 
              className="skip-btn"
              onClick={handleSkip}
              disabled={actionLoading}
              data-testid="skip-onboarding-btn"
            >
              <SkipForward size={16} />
              Skip for now
            </button>
          )}
        </div>

        {/* Step indicators */}
        <div className="step-indicator">
          Step {currentStep} of {STEPS.length}
        </div>
      </div>
    </div>
  );
};

// ============== ONBOARDING CHECK COMPONENT ==============
export const OnboardingCheck = ({ children }) => {
  const [checking, setChecking] = useState(true);
  const [needsOnboarding, setNeedsOnboarding] = useState(false);
  const navigate = useNavigate();
  const { user, isAuthenticated } = useAuth();

  useEffect(() => {
    const checkOnboarding = async () => {
      if (!isAuthenticated) {
        setChecking(false);
        return;
      }

      try {
        const res = await axios.get(`${API}/api/workspace/onboarding`);
        const { progress } = res.data;
        
        // If onboarding not completed, redirect
        if (!progress.onboarding_completed) {
          setNeedsOnboarding(true);
          navigate('/onboarding', { replace: true });
        }
      } catch (err) {
        // If workspace not found or error, continue to dashboard
        console.error('Onboarding check failed:', err);
      } finally {
        setChecking(false);
      }
    };

    checkOnboarding();
  }, [isAuthenticated, navigate, user]);

  if (checking) {
    return (
      <div className="onboarding-loading">
        <div className="cyber-loader"></div>
        <span>Loading...</span>
      </div>
    );
  }

  if (needsOnboarding) {
    return null; // Will redirect
  }

  return children;
};

export default { OnboardingWizard, OnboardingCheck };
