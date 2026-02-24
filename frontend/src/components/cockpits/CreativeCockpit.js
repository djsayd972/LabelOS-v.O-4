// LabelOS V3 - Creative Cockpit
// Asset board, validation queue, creative workflow
// NON-DESTRUCTIVE: New UI layer

import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../Auth';
import { CockpitAssistantV2 } from './CockpitAssistantV2';
import MusicNewsWidget from '../dashboard/MusicNewsWidget';
import './CockpitAssistantV2.css';
import { 
  Image, FileAudio, Video, CheckCircle, Clock, 
  MessageSquare, Upload, Palette, ArrowRight
} from 'lucide-react';
import './CockpitStyles.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

// Asset card
const AssetCard = ({ asset, onClick }) => {
  const iconMap = {
    image: Image,
    audio: FileAudio,
    video: Video
  };
  const Icon = iconMap[asset.type] || Image;

  return (
    <div className="asset-card" onClick={onClick}>
      <div className="asset-preview">
        {asset.thumbnail_url ? (
          <img src={asset.thumbnail_url} alt={asset.name} />
        ) : (
          <Icon size={32} />
        )}
      </div>
      <div className="asset-info">
        <h4>{asset.name}</h4>
        <span className={`asset-status ${asset.status?.toLowerCase()}`}>
          {asset.status}
        </span>
      </div>
    </div>
  );
};

// Validation item
const ValidationItem = ({ item, onValidate }) => (
  <div className="validation-item">
    <div className="validation-preview">
      {item.type === 'image' ? <Image size={20} /> : <FileAudio size={20} />}
    </div>
    <div className="validation-content">
      <h4>{item.name}</h4>
      <p>Soumis par {item.submitted_by}</p>
    </div>
    <div className="validation-actions">
      <button className="btn-validate" onClick={() => onValidate(item.id, true)}>
        <CheckCircle size={16} />
      </button>
      <button className="btn-comment" onClick={() => onValidate(item.id, false)}>
        <MessageSquare size={16} />
      </button>
    </div>
  </div>
);

export const CreativeCockpit = ({ user }) => {
  const navigate = useNavigate();
  const { token } = useAuth();
  const [assets, setAssets] = useState([]);
  const [pendingValidation, setPendingValidation] = useState([]);
  const [stats, setStats] = useState({
    totalAssets: 0,
    pendingReview: 0,
    approved: 0,
    myUploads: 0
  });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // For now, use mock data until assets API is implemented
    setLoading(false);
  }, [token]);

  return (
    <div className="cockpit creative" data-testid="creative-cockpit">
      {/* Header */}
      <header className="cockpit-header">
        <div className="header-left">
          <h1>Cockpit Créatif</h1>
          <p>Assets, validations et workflow créatif</p>
        </div>
        <div className="header-right">
          <button className="btn-primary-sm" onClick={() => navigate('/legal-vault?action=upload')}>
            <Upload size={18} /> Upload Asset
          </button>
        </div>
      </header>

      {/* Today Widget - Assistant Creative V2 */}
      <CockpitAssistantV2 />

      {/* Stats Row */}
      <section className="stats-row">
        <div className="stat-card purple">
          <Image size={20} />
          <div className="stat-content">
            <span className="stat-value">{stats.totalAssets}</span>
            <span className="stat-label">Total Assets</span>
          </div>
        </div>
        <div className="stat-card orange">
          <Clock size={20} />
          <div className="stat-content">
            <span className="stat-value">{stats.pendingReview}</span>
            <span className="stat-label">En review</span>
          </div>
        </div>
        <div className="stat-card green">
          <CheckCircle size={20} />
          <div className="stat-content">
            <span className="stat-value">{stats.approved}</span>
            <span className="stat-label">Approuvés</span>
          </div>
        </div>
        <div className="stat-card blue">
          <Upload size={20} />
          <div className="stat-content">
            <span className="stat-value">{stats.myUploads}</span>
            <span className="stat-label">Mes uploads</span>
          </div>
        </div>
      </section>

      {/* Main Grid */}
      <div className="cockpit-grid two-col">
        {/* Asset Gallery */}
        <section className="cockpit-section">
          <div className="section-header">
            <h2>Assets Récents</h2>
            <button className="link-btn" onClick={() => navigate('/legal-vault')}>
              Voir tout <ArrowRight size={14} />
            </button>
          </div>
          <div className="assets-grid">
            {assets.length === 0 ? (
              <div className="empty-state">
                <Palette size={32} />
                <p>Aucun asset</p>
                <button onClick={() => navigate('/legal-vault')} className="btn-secondary-sm">
                  Uploader un asset
                </button>
              </div>
            ) : (
              assets.map(asset => (
                <AssetCard 
                  key={asset.id} 
                  asset={asset} 
                  onClick={() => navigate(`/legal-vault`)}
                />
              ))
            )}
          </div>
        </section>

        {/* Validation Queue */}
        <section className="cockpit-section">
          <div className="section-header">
            <h2>File de Validation</h2>
          </div>
          <div className="validation-list">
            {pendingValidation.length === 0 ? (
              <p className="no-items">Aucun asset en attente de validation</p>
            ) : (
              pendingValidation.map(item => (
                <ValidationItem 
                  key={item.id} 
                  item={item}
                  onValidate={(id, approved) => console.log('Validate:', id, approved)}
                />
              ))
            )}
          </div>

          {/* Quick Links */}
          <h2 style={{ marginTop: '1.5rem' }}>Accès Rapide</h2>
          <div className="quick-links compact">
            <button onClick={() => navigate('/legal-vault')} className="quick-link">
              <Image size={18} /> Documents
            </button>
            <button onClick={() => navigate('/pms')} className="quick-link">
              <FileAudio size={18} /> Mes Tâches
            </button>
            <button onClick={() => navigate('/projects')} className="quick-link">
              <Video size={18} /> Projets
            </button>
          </div>
        </section>
      </div>

      {/* Music Industry News */}
      <section className="cockpit-section full-width" style={{ marginTop: '1.5rem' }}>
        <MusicNewsWidget maxItems={6} compact />
      </section>
    </div>
  );
};

export default CreativeCockpit;
