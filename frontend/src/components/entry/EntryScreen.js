// LabelOS V3 - Entry Screen
// Professional entry point with 3 clear options
// NON-DESTRUCTIVE: New layer, does not modify existing auth

import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Building2, Users, Play, ArrowRight, Sparkles } from 'lucide-react';
import { JoinWorkspaceFlow } from './JoinWorkspaceFlow';
import { CreateWorkspaceFlow } from './CreateWorkspaceFlow';
import { DemoModeFlow } from './DemoModeFlow';
import './EntryScreen.css';

// Entry options
const ENTRY_OPTIONS = {
  NONE: 'none',
  JOIN: 'join',
  CREATE: 'create',
  DEMO: 'demo'
};

export const EntryScreen = () => {
  const [selectedOption, setSelectedOption] = useState(ENTRY_OPTIONS.NONE);
  const navigate = useNavigate();

  // Render selected flow
  if (selectedOption === ENTRY_OPTIONS.JOIN) {
    return <JoinWorkspaceFlow onBack={() => setSelectedOption(ENTRY_OPTIONS.NONE)} />;
  }

  if (selectedOption === ENTRY_OPTIONS.CREATE) {
    return <CreateWorkspaceFlow onBack={() => setSelectedOption(ENTRY_OPTIONS.NONE)} />;
  }

  if (selectedOption === ENTRY_OPTIONS.DEMO) {
    return <DemoModeFlow onBack={() => setSelectedOption(ENTRY_OPTIONS.NONE)} />;
  }

  // Main entry screen
  return (
    <div className="entry-screen" data-testid="entry-screen">
      <div className="entry-container">
        {/* Logo & Branding */}
        <div className="entry-header">
          <img src="/labelos-logo.png" alt="LabelOS" className="entry-logo" />
          <h1>Bienvenue sur LabelOS</h1>
          <p>Le système d'exploitation pour labels de musique</p>
        </div>

        {/* Entry Options */}
        <div className="entry-options">
          {/* Join a Label */}
          <button
            className="entry-option-card"
            onClick={() => setSelectedOption(ENTRY_OPTIONS.JOIN)}
            data-testid="entry-join-btn"
          >
            <div className="option-icon join">
              <Users size={32} />
            </div>
            <div className="option-content">
              <h3>Rejoindre un label</h3>
              <p>Demander l'accès à un workspace existant</p>
            </div>
            <ArrowRight size={20} className="option-arrow" />
          </button>

          {/* Create a Label */}
          <button
            className="entry-option-card"
            onClick={() => setSelectedOption(ENTRY_OPTIONS.CREATE)}
            data-testid="entry-create-btn"
          >
            <div className="option-icon create">
              <Building2 size={32} />
            </div>
            <div className="option-content">
              <h3>Créer un label</h3>
              <p>Démarrer votre propre workspace</p>
            </div>
            <ArrowRight size={20} className="option-arrow" />
          </button>

          {/* Explore Demo */}
          <button
            className="entry-option-card demo"
            onClick={() => setSelectedOption(ENTRY_OPTIONS.DEMO)}
            data-testid="entry-demo-btn"
          >
            <div className="option-icon demo">
              <Play size={32} />
            </div>
            <div className="option-content">
              <h3>Explorer la démo</h3>
              <p>Découvrir LabelOS avec des données exemple</p>
            </div>
            <ArrowRight size={20} className="option-arrow" />
          </button>
        </div>

        {/* Already have account */}
        <div className="entry-footer">
          <p>Déjà un compte ?</p>
          <button 
            className="login-link" 
            onClick={() => navigate('/login')}
            data-testid="entry-login-link"
          >
            Se connecter
          </button>
        </div>
      </div>

      {/* Decorative elements */}
      <div className="entry-decoration">
        <Sparkles size={24} className="sparkle s1" />
        <Sparkles size={16} className="sparkle s2" />
        <Sparkles size={20} className="sparkle s3" />
      </div>
    </div>
  );
};

export default EntryScreen;
