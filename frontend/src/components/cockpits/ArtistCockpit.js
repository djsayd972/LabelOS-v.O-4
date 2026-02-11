// LabelOS V3 - Artist Cockpit
// Personal releases, status tracking, collaboration
// NON-DESTRUCTIVE: New UI layer

import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../Auth';
import { CockpitAssistantV2 } from './CockpitAssistantV2';
import './CockpitAssistantV2.css';
import { 
  Music, Disc, TrendingUp, Calendar, MessageCircle,
  Play, Clock, CheckCircle, ArrowRight, Headphones
} from 'lucide-react';
import './CockpitStyles.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

// Release card for artist
const MyReleaseCard = ({ release, onClick }) => (
  <div className="my-release-card" onClick={onClick}>
    <div className="release-artwork">
      {release.cover_url ? (
        <img src={release.cover_url} alt={release.title} />
      ) : (
        <Disc size={40} />
      )}
      <div className="play-overlay">
        <Play size={24} />
      </div>
    </div>
    <div className="release-details">
      <h4>{release.title}</h4>
      <p>{release.type} • {release.tracks_count || 0} titres</p>
      <div className={`release-status-badge ${release.status?.toLowerCase()}`}>
        {release.status === 'RELEASED' ? <CheckCircle size={14} /> : <Clock size={14} />}
        {release.status}
      </div>
    </div>
  </div>
);

// Stats card
const ArtistStat = ({ icon: Icon, value, label, trend }) => (
  <div className="artist-stat">
    <Icon size={24} />
    <div className="stat-data">
      <span className="value">{value}</span>
      <span className="label">{label}</span>
    </div>
    {trend && <span className={`trend ${trend > 0 ? 'up' : 'down'}`}>{trend > 0 ? '+' : ''}{trend}%</span>}
  </div>
);

// Collab item
const CollabItem = ({ collab }) => (
  <div className="collab-item">
    <div className="collab-avatar">
      {collab.partner_name?.charAt(0) || '?'}
    </div>
    <div className="collab-info">
      <h4>{collab.title}</h4>
      <p>avec {collab.partner_name}</p>
    </div>
    <span className={`collab-status ${collab.status}`}>{collab.status}</span>
  </div>
);

export const ArtistCockpit = ({ user }) => {
  const navigate = useNavigate();
  const { token } = useAuth();
  const [releases, setReleases] = useState([]);
  const [collabs, setCollabs] = useState([]);
  const [stats, setStats] = useState({
    totalReleases: 0,
    streams: 0,
    followers: 0,
    upcoming: 0
  });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      if (!token) return;
      
      try {
        // Fetch artist's releases
        const releasesRes = await fetch(`${API_URL}/api/pms/releases?artist_id=${user?.id}`, {
          headers: { 'Authorization': `Bearer ${token}` }
        });

        if (releasesRes.ok) {
          const data = await releasesRes.json();
          const myReleases = data.releases || [];
          setReleases(myReleases.slice(0, 4));

          setStats({
            totalReleases: myReleases.length,
            streams: 0, // Would come from DSP integration
            followers: 0,
            upcoming: myReleases.filter(r => r.status === 'SCHEDULED').length
          });
        }
      } catch (err) {
        console.error('Failed to fetch artist data:', err);
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, [token, user?.id]);

  return (
    <div className="cockpit artist" data-testid="artist-cockpit">
      {/* Header */}
      <header className="cockpit-header artist-header">
        <div className="artist-profile">
          <div className="artist-avatar">
            {user?.avatar_url ? (
              <img src={user.avatar_url} alt={user.name} />
            ) : (
              <span>{user?.name?.charAt(0) || '?'}</span>
            )}
          </div>
          <div className="artist-info">
            <h1>{user?.name || 'Artiste'}</h1>
            <p>Bienvenue dans votre espace artiste</p>
          </div>
        </div>
      </header>

      {/* Today Widget - Assistant Artiste */}
      <CockpitTodayWidget roleName="Assistant Artiste" />

      {/* Stats */}
      <section className="artist-stats">
        <ArtistStat icon={Disc} value={stats.totalReleases} label="Releases" />
        <ArtistStat icon={Headphones} value={stats.streams.toLocaleString()} label="Streams" trend={12} />
        <ArtistStat icon={Calendar} value={stats.upcoming} label="À venir" />
      </section>

      {/* Main Grid */}
      <div className="cockpit-grid two-col">
        {/* My Releases */}
        <section className="cockpit-section">
          <div className="section-header">
            <h2>Mes Releases</h2>
            <button className="link-btn" onClick={() => navigate('/artist/releases')}>
              Voir tout <ArrowRight size={14} />
            </button>
          </div>
          <div className="my-releases-grid">
            {releases.length === 0 ? (
              <div className="empty-state">
                <Music size={32} />
                <p>Aucune release</p>
              </div>
            ) : (
              releases.map(release => (
                <MyReleaseCard 
                  key={release.id} 
                  release={release} 
                  onClick={() => navigate(`/artist/releases/${release.id}`)}
                />
              ))
            )}
          </div>
        </section>

        {/* Collaborations & Activity */}
        <section className="cockpit-section">
          <h2>Collaborations</h2>
          <div className="collabs-list">
            {collabs.length === 0 ? (
              <p className="no-items">Aucune collaboration en cours</p>
            ) : (
              collabs.map(collab => (
                <CollabItem key={collab.id} collab={collab} />
              ))
            )}
          </div>

          {/* Quick Links */}
          <h2 style={{ marginTop: '1.5rem' }}>Accès Rapide</h2>
          <div className="quick-links compact">
            <button onClick={() => navigate('/artist/profile')} className="quick-link">
              Mon Profil
            </button>
            <button onClick={() => navigate('/artist/stats')} className="quick-link">
              <TrendingUp size={18} /> Statistiques
            </button>
            <button onClick={() => navigate('/messages')} className="quick-link">
              <MessageCircle size={18} /> Messages
            </button>
          </div>
        </section>
      </div>
    </div>
  );
};

export default ArtistCockpit;
