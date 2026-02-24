// LabelOS V3 - Partner Cockpit
// Read-only scoped projects, collaboration view
// NON-DESTRUCTIVE: New UI layer

import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../Auth';
import { CockpitAssistantV2 } from './CockpitAssistantV2';
import MusicNewsWidget from '../dashboard/MusicNewsWidget';
import './CockpitAssistantV2.css';
import { 
  Eye, FolderKanban, Music, FileText, Calendar,
  Clock, Users, ArrowRight, ExternalLink, Mail
} from 'lucide-react';
import './CockpitStyles.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

// Project card (read-only)
const ProjectCard = ({ project, onClick }) => (
  <div className="project-card readonly" onClick={onClick}>
    <div className="project-icon">
      <FolderKanban size={24} />
    </div>
    <div className="project-info">
      <h4>{project.name}</h4>
      <p>{project.description}</p>
    </div>
    <div className="project-meta">
      <span><Calendar size={14} /> {new Date(project.updated_at).toLocaleDateString('fr-FR')}</span>
    </div>
    <Eye size={16} className="readonly-indicator" />
  </div>
);

// Shared release
const SharedRelease = ({ release }) => (
  <div className="shared-release">
    <div className="release-cover-sm">
      {release.cover_url ? (
        <img src={release.cover_url} alt={release.title} />
      ) : (
        <Music size={20} />
      )}
    </div>
    <div className="release-info">
      <h4>{release.title}</h4>
      <p>{release.artist_name}</p>
    </div>
    <span className={`status-badge ${release.status?.toLowerCase()}`}>
      {release.status}
    </span>
  </div>
);

// Document preview
const SharedDoc = ({ doc }) => (
  <div className="shared-doc">
    <FileText size={18} />
    <span>{doc.name}</span>
    <ExternalLink size={14} className="view-icon" />
  </div>
);

export const PartnerCockpit = ({ user }) => {
  const navigate = useNavigate();
  const { token } = useAuth();
  const [projects, setProjects] = useState([]);
  const [releases, setReleases] = useState([]);
  const [docs, setDocs] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      if (!token) return;
      
      try {
        // Fetch shared releases (limited access)
        const releasesRes = await fetch(`${API_URL}/api/pms/releases`, {
          headers: { 'Authorization': `Bearer ${token}` }
        });

        if (releasesRes.ok) {
          const data = await releasesRes.json();
          // Partners only see releases they're tagged on
          setReleases((data.releases || []).slice(0, 5));
        }
      } catch (err) {
        console.error('Failed to fetch partner data:', err);
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, [token]);

  return (
    <div className="cockpit partner" data-testid="partner-cockpit">
      {/* Header */}
      <header className="cockpit-header partner-header">
        <div className="header-left">
          <div className="partner-badge">
            <Eye size={20} />
            <span>Vue Partenaire</span>
          </div>
          <h1>Bienvenue, {user?.name}</h1>
          <p>Accès en lecture seule aux projets partagés</p>
        </div>
        <div className="header-right">
          <a 
            href="mailto:contact@labelos.io?subject=Contact%20Partenaire" 
            className="btn-secondary-sm"
            data-testid="contact-label-btn"
          >
            <Mail size={16} /> Contacter le Label
          </a>
        </div>
      </header>

      {/* Today Widget - Assistant Partenaire V2 */}
      <CockpitAssistantV2 />

      {/* Access Notice */}
      <div className="access-notice">
        <Eye size={18} />
        <p>Vous avez un accès en <strong>lecture seule</strong> aux projets partagés avec vous.</p>
      </div>

      {/* Main Grid */}
      <div className="cockpit-grid two-col">
        {/* Shared Projects */}
        <section className="cockpit-section">
          <div className="section-header">
            <h2>Projets Partagés</h2>
          </div>
          <div className="projects-list">
            {projects.length === 0 ? (
              <div className="empty-state">
                <FolderKanban size={32} />
                <p>Aucun projet partagé</p>
              </div>
            ) : (
              projects.map(project => (
                <ProjectCard 
                  key={project.id} 
                  project={project}
                  onClick={() => navigate(`/projects/${project.id}`)}
                />
              ))
            )}
          </div>
        </section>

        {/* Shared Releases & Docs */}
        <section className="cockpit-section">
          <h2>Releases</h2>
          <div className="shared-releases">
            {releases.length === 0 ? (
              <p className="no-items">Aucune release partagée</p>
            ) : (
              releases.map(release => (
                <SharedRelease key={release.id} release={release} />
              ))
            )}
          </div>

          <h2 style={{ marginTop: '1.5rem' }}>Documents</h2>
          <div className="shared-docs">
            {docs.length === 0 ? (
              <p className="no-items">Aucun document partagé</p>
            ) : (
              docs.map(doc => (
                <SharedDoc key={doc.id} doc={doc} />
              ))
            )}
          </div>
        </section>
      </div>

      {/* Music Industry News */}
      <section className="cockpit-section full-width" style={{ marginTop: '1.5rem' }}>
        <MusicNewsWidget maxItems={6} compact />
      </section>

      {/* Contact Support */}
      <div className="partner-footer">
        <p>Besoin d'aide ? <button className="link-btn">Contacter le label</button></p>
      </div>
    </div>
  );
};

export default PartnerCockpit;
