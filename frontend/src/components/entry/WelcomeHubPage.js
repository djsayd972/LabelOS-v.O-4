// LabelOS Entry Blueprint v1
// /welcome - 3 distinct tunnels: Demo | Create | Join

import { useState, useEffect } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../Auth';
import { 
  Play, Building2, Users, ArrowRight, LogIn, 
  Sparkles, Zap, Shield, ChevronRight
} from 'lucide-react';
import './WelcomeHub.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

// Entry Card Component
const EntryCard = ({ 
  icon: Icon, 
  iconBg, 
  title, 
  description, 
  features,
  buttonText, 
  buttonVariant = 'primary',
  onClick,
  testId
}) => (
  <div className="entry-card" data-testid={testId}>
    <div className="entry-card-icon" style={{ background: iconBg }}>
      <Icon size={32} />
    </div>
    <div className="entry-card-content">
      <h3>{title}</h3>
      <p>{description}</p>
      {features && (
        <ul className="entry-features">
          {features.map((f, i) => (
            <li key={i}><ChevronRight size={14} /> {f}</li>
          ))}
        </ul>
      )}
    </div>
    <button 
      className={`entry-card-btn ${buttonVariant}`}
      onClick={onClick}
      data-testid={`${testId}-btn`}
    >
      {buttonText} <ArrowRight size={18} />
    </button>
  </div>
);

export const WelcomeHubPage = () => {
  const navigate = useNavigate();
  const { isAuthenticated, token, user } = useAuth();
  const [membershipStatus, setMembershipStatus] = useState(null);
  const [loading, setLoading] = useState(true);

  // Check membership status for authenticated users
  useEffect(() => {
    const fetchStatus = async () => {
      if (!isAuthenticated || !token) {
        setLoading(false);
        return;
      }

      try {
        const res = await fetch(`${API_URL}/api/entry/membership-status`, {
          headers: { 'Authorization': `Bearer ${token}` }
        });
        if (res.ok) {
          const data = await res.json();
          setMembershipStatus(data);
          
          // Auto-redirect if has active membership (not demo)
          if (data.has_active_membership && data.primary_workspace && 
              data.primary_workspace.mode !== 'DEMO') {
            navigate('/');
            return;
          }
        }
      } catch (err) {
        console.error('Failed to fetch membership status:', err);
      }
      setLoading(false);
    };

    fetchStatus();
  }, [isAuthenticated, token, navigate]);

  if (loading) {
    return (
      <div className="welcome-hub loading" data-testid="welcome-loading">
        <div className="loading-spinner"></div>
        <p>Chargement...</p>
      </div>
    );
  }

  return (
    <div className="welcome-hub" data-testid="welcome-hub">
      <div className="welcome-container">
        {/* Header */}
        <header className="welcome-header">
          <div className="logo-badge">
            <Sparkles size={28} />
          </div>
          <h1>LabelOS</h1>
          <p className="tagline">Le système d'exploitation pour labels de musique</p>
        </header>

        {/* 3 Entry Tunnels */}
        <div className="entry-tunnels">
          
          {/* Tunnel 1: DEMO */}
          <EntryCard
            icon={Play}
            iconBg="linear-gradient(135deg, rgba(168, 85, 247, 0.2), rgba(168, 85, 247, 0.1))"
            title="Découvrir la démo"
            description="Explorez LabelOS en 10 secondes avec des données exemple"
            features={[
              "Artistes, projets, releases pré-remplis",
              "Budget et planning exemple",
              "Aucune inscription requise"
            ]}
            buttonText="Lancer la démo"
            buttonVariant="demo"
            onClick={() => navigate('/demo')}
            testId="entry-demo"
          />

          {/* Tunnel 2: CREATE */}
          <EntryCard
            icon={Building2}
            iconBg="linear-gradient(135deg, rgba(0, 224, 198, 0.2), rgba(0, 224, 198, 0.1))"
            title="Créer mon label"
            description="Démarrez votre propre workspace et invitez votre équipe"
            features={[
              "Configuration personnalisée",
              "Invitez votre équipe",
              "Mode interne ou commercial"
            ]}
            buttonText="Créer mon label"
            buttonVariant="primary"
            onClick={() => navigate('/create-label')}
            testId="entry-create"
          />

          {/* Tunnel 3: JOIN */}
          <EntryCard
            icon={Users}
            iconBg="linear-gradient(135deg, rgba(59, 130, 246, 0.2), rgba(59, 130, 246, 0.1))"
            title="Rejoindre un label"
            description="Demandez l'accès à un workspace existant"
            features={[
              "Code d'invitation ou nom du label",
              "Validation par l'admin",
              "Accès selon votre rôle"
            ]}
            buttonText="Rejoindre"
            buttonVariant="secondary"
            onClick={() => navigate('/join')}
            testId="entry-join"
          />

        </div>

        {/* Pending Status Banner */}
        {membershipStatus?.has_pending_only && (
          <div className="pending-banner" data-testid="pending-banner">
            <Shield size={20} />
            <span>Vous avez {membershipStatus.pending_count} demande(s) en attente de validation</span>
            <Link to="/join/pending" className="banner-link">
              Voir le statut <ArrowRight size={16} />
            </Link>
          </div>
        )}

        {/* Footer */}
        <footer className="welcome-footer">
          {!isAuthenticated ? (
            <p>
              Déjà un compte ? 
              <button onClick={() => navigate('/login')} className="login-link">
                <LogIn size={16} /> Se connecter
              </button>
            </p>
          ) : (
            <p className="logged-as">
              Connecté en tant que <strong>{user?.name || user?.email}</strong>
            </p>
          )}
        </footer>
      </div>

      {/* Decorative background */}
      <div className="welcome-bg">
        <div className="bg-gradient-1"></div>
        <div className="bg-gradient-2"></div>
        <div className="bg-grid"></div>
      </div>
    </div>
  );
};

export default WelcomeHubPage;
