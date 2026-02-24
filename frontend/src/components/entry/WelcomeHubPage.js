// LabelOS Entry Blueprint v2 - Redesigned Welcome Hub
// /welcome - 3 distinct tunnels: Demo | Create | Join
// More impactful and clearer design

import { useState, useEffect } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../Auth';
import { 
  Play, Building2, Users, ArrowRight, LogIn, 
  Sparkles, Shield, Clock, Rocket, Check, Star
} from 'lucide-react';
import './WelcomeHub.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

// Redesigned Entry Card Component
const EntryCard = ({ 
  icon: Icon, 
  accentColor,
  badge,
  title, 
  subtitle,
  description, 
  features,
  buttonText, 
  buttonVariant = 'primary',
  highlighted = false,
  onClick,
  testId
}) => (
  <div 
    className={`entry-card-v2 ${highlighted ? 'entry-card-v2--highlighted' : ''}`} 
    data-testid={testId}
    style={{ '--accent-color': accentColor }}
  >
    {badge && (
      <div className="entry-card-v2__badge">
        <Star size={12} />
        {badge}
      </div>
    )}
    
    <div className="entry-card-v2__icon">
      <Icon size={28} />
    </div>
    
    <div className="entry-card-v2__content">
      <h3 className="entry-card-v2__title">{title}</h3>
      {subtitle && <span className="entry-card-v2__subtitle">{subtitle}</span>}
      <p className="entry-card-v2__description">{description}</p>
      
      {features && (
        <ul className="entry-card-v2__features">
          {features.map((f, i) => (
            <li key={i}>
              <Check size={14} />
              <span>{f}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
    
    <button 
      className={`entry-card-v2__btn entry-card-v2__btn--${buttonVariant}`}
      onClick={onClick}
      data-testid={`${testId}-btn`}
    >
      <span>{buttonText}</span>
      <ArrowRight size={18} />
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
      <div className="welcome-hub-v2 welcome-hub-v2--loading" data-testid="welcome-loading">
        <div className="loading-spinner"></div>
        <p>Chargement...</p>
      </div>
    );
  }

  return (
    <div className="welcome-hub-v2" data-testid="welcome-hub">
      <div className="welcome-container-v2">
        {/* Header */}
        <header className="welcome-header-v2">
          <div className="logo-badge-v2">
            <Sparkles size={32} />
          </div>
          <h1 className="welcome-title-v2">LabelOS</h1>
          <p className="welcome-tagline-v2">Le système d'exploitation pour labels de musique</p>
        </header>

        {/* 3 Entry Tunnels */}
        <div className="entry-tunnels-v2">
          
          {/* Tunnel 1: DEMO - Explorer gratuitement */}
          <EntryCard
            icon={Play}
            accentColor="#a855f7"
            title="Découvrir la démo"
            subtitle="Gratuit • Sans inscription"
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

          {/* Tunnel 2: CREATE - Créer son label (HIGHLIGHTED) */}
          <EntryCard
            icon={Building2}
            accentColor="#00E0C6"
            badge="Recommandé"
            highlighted={true}
            title="Créer mon label"
            subtitle="Commencez maintenant"
            description="Démarrez votre propre workspace et invitez votre équipe"
            features={[
              "Configuration personnalisée",
              "Invitez votre équipe",
              "Mode interne ou commercial"
            ]}
            buttonText="Créer mon label"
            buttonVariant="primary"
            onClick={() => navigate('/pricing')}
            testId="entry-create"
          />

          {/* Tunnel 3: JOIN - Rejoindre une équipe */}
          <EntryCard
            icon={Users}
            accentColor="#3b82f6"
            title="Rejoindre un label"
            subtitle="Invitation requise"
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
          <div className="pending-banner-v2" data-testid="pending-banner">
            <Clock size={20} />
            <span>Vous avez <strong>{membershipStatus.pending_count}</strong> demande(s) en attente de validation</span>
            <Link to="/join/pending" className="pending-banner-v2__link">
              Voir le statut <ArrowRight size={16} />
            </Link>
          </div>
        )}

        {/* Footer */}
        <footer className="welcome-footer-v2">
          {!isAuthenticated ? (
            <p>
              Déjà un compte ? 
              <button onClick={() => navigate('/login')} className="login-link-v2">
                <LogIn size={16} /> Se connecter
              </button>
            </p>
          ) : (
            <p className="logged-as-v2">
              Connecté en tant que <strong>{user?.name || user?.email}</strong>
            </p>
          )}
        </footer>
      </div>

      {/* Decorative background */}
      <div className="welcome-bg-v2">
        <div className="bg-glow bg-glow--1"></div>
        <div className="bg-glow bg-glow--2"></div>
        <div className="bg-glow bg-glow--3"></div>
        <div className="bg-grid-v2"></div>
      </div>
    </div>
  );
};

export default WelcomeHubPage;
