// LabelOS V3 - Demo Mode Flow
// Guided exploration with sample data
// NON-DESTRUCTIVE: Creates isolated demo experience

import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { 
  ArrowLeft, Play, Music, FolderKanban, Users, FileText,
  CheckCircle, Loader, Sparkles, ArrowRight
} from 'lucide-react';
import './EntryScreen.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

// Demo features to showcase
const DEMO_FEATURES = [
  { icon: Music, title: 'Gestion des artistes', desc: 'Catalogue, contrats, collaborations' },
  { icon: FolderKanban, title: 'Projets & Releases', desc: 'Pipeline de production complet' },
  { icon: Users, title: 'Équipe & Rôles', desc: 'RBAC professionnel' },
  { icon: FileText, title: 'Documents légaux', desc: 'Vault sécurisé' }
];

export const DemoModeFlow = ({ onBack }) => {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [ready, setReady] = useState(false);

  // Start demo mode
  const handleStartDemo = async () => {
    setLoading(true);

    try {
      // Try to create demo session or use existing demo flow
      // For now, navigate to register with demo flag
      // This could be enhanced to create a temporary demo workspace
      
      // Simulate brief loading for UX
      await new Promise(resolve => setTimeout(resolve, 1500));
      
      setReady(true);
    } catch (err) {
      console.error('Demo setup failed:', err);
    } finally {
      setLoading(false);
    }
  };

  // Ready state - Demo is prepared
  if (ready) {
    return (
      <div className="entry-screen" data-testid="demo-ready">
        <div className="entry-container flow-container">
          <div className="flow-success demo-ready">
            <div className="success-icon demo">
              <Sparkles size={64} />
            </div>
            <h2>Démo prête !</h2>
            <p>Explorez LabelOS avec des données exemple. Vous pouvez quitter la démo à tout moment.</p>
            
            <div className="demo-actions">
              <button 
                onClick={() => navigate('/register?mode=demo')} 
                className="btn-primary"
                data-testid="demo-enter-btn"
              >
                Entrer dans la démo <ArrowRight size={18} />
              </button>
              <button onClick={onBack} className="btn-secondary">
                Retour
              </button>
            </div>

            <div className="demo-note">
              <p>Note: Les données de démo sont réinitialisées périodiquement.</p>
            </div>
          </div>
        </div>
      </div>
    );
  }

  // Loading state
  if (loading) {
    return (
      <div className="entry-screen" data-testid="demo-loading">
        <div className="entry-container flow-container">
          <div className="demo-loading">
            <Loader size={48} className="spin" />
            <h2>Préparation de la démo...</h2>
            <p>Création de l'environnement de démonstration</p>
          </div>
        </div>
      </div>
    );
  }

  // Main demo intro
  return (
    <div className="entry-screen" data-testid="demo-intro">
      <div className="entry-container flow-container wide">
        <button onClick={onBack} className="back-btn">
          <ArrowLeft size={20} /> Retour
        </button>

        <div className="flow-header">
          <Play size={32} />
          <h2>Découvrir LabelOS</h2>
          <p>Explorez toutes les fonctionnalités avec un environnement de démonstration</p>
        </div>

        {/* Feature showcase */}
        <div className="demo-features">
          {DEMO_FEATURES.map((feature, idx) => (
            <div key={idx} className="demo-feature-card">
              <div className="feature-icon">
                <feature.icon size={24} />
              </div>
              <div className="feature-content">
                <h4>{feature.title}</h4>
                <p>{feature.desc}</p>
              </div>
              <CheckCircle size={18} className="feature-check" />
            </div>
          ))}
        </div>

        {/* What's included */}
        <div className="demo-includes">
          <h4>La démo inclut :</h4>
          <ul>
            <li>3 artistes exemple avec discographies</li>
            <li>5 projets en différents états</li>
            <li>Équipe de 4 membres avec rôles variés</li>
            <li>Documents et contrats exemple</li>
            <li>Pipeline de releases en cours</li>
          </ul>
        </div>

        <button 
          onClick={handleStartDemo} 
          className="btn-primary full-width demo-start-btn"
          data-testid="demo-start-btn"
        >
          <Sparkles size={18} /> Lancer la démo
        </button>

        <div className="demo-footer">
          <p>
            Prêt à commencer pour de vrai ?{' '}
            <button onClick={() => navigate('/register')} className="link-btn">
              Créer un compte
            </button>
          </p>
        </div>
      </div>
    </div>
  );
};

export default DemoModeFlow;
