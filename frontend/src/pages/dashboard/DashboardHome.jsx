/**
 * LabelOS Dashboard Home — Refactored with UI Kit
 * TICKET 2: Apple-level UX, WCAG AA compliant
 */
import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { 
  Music, Users, FolderKanban, Handshake, FileText, TrendingUp,
  Clock, Database, ChevronRight, Plus, ArrowUpRight, Activity,
  CheckCircle, AlertCircle, Loader2
} from 'lucide-react';
import { useAuth } from '@/components/Auth';
import MusicNewsWidget from '@/components/dashboard/MusicNewsWidget';
import axios from 'axios';
import './DashboardHome.css';

const API = process.env.REACT_APP_BACKEND_URL;

// ============== STAT CARD ==============
const StatCard = ({ icon: Icon, label, value, trend, to }) => {
  const navigate = useNavigate();
  
  return (
    <button 
      className="los-stat-card"
      onClick={() => to && navigate(to)}
      data-testid={`stat-${label.toLowerCase().replace(/\s/g, '-')}`}
    >
      <div className="los-stat-card__icon">
        <Icon size={20} />
      </div>
      <div className="los-stat-card__content">
        <span className="los-stat-card__value">{value}</span>
        <span className="los-stat-card__label">{label}</span>
      </div>
      {trend && (
        <div className={`los-stat-card__trend ${trend > 0 ? 'los-stat-card__trend--up' : ''}`}>
          <TrendingUp size={14} />
          <span>{trend > 0 ? '+' : ''}{trend}%</span>
        </div>
      )}
      <ChevronRight size={16} className="los-stat-card__chevron" />
    </button>
  );
};

// ============== ACTIVITY ITEM ==============
const ActivityItem = ({ action, type, name, time, onClick }) => (
  <button className="los-activity-item" onClick={onClick} data-testid={`activity-${name}`}>
    <div className="los-activity-item__dot" />
    <div className="los-activity-item__content">
      <span className="los-activity-item__action">{action}</span>
      <span className="los-activity-item__type">{type}:</span>
      <span className="los-activity-item__name">{name}</span>
    </div>
    <span className="los-activity-item__time">{time}</span>
  </button>
);

// ============== MINI TABLE ==============
const MiniTable = ({ title, icon: Icon, data, columns, linkTo, emptyMessage }) => {
  const navigate = useNavigate();

  return (
    <div className="los-mini-table" data-testid={`table-${title.toLowerCase()}`}>
      <div className="los-mini-table__header">
        <div className="los-mini-table__title">
          <Icon size={16} />
          <h3>{title}</h3>
        </div>
        <Link to={linkTo} className="los-mini-table__link">
          Voir tout <ChevronRight size={14} />
        </Link>
      </div>
      
      {data?.length > 0 ? (
        <div className="los-mini-table__list">
          {data.slice(0, 4).map((item, i) => (
            <button 
              key={item.id || i}
              className="los-mini-table__row"
              onClick={() => navigate(`${linkTo}/${item.id}`)}
              data-testid={`mini-row-${item.id}`}
            >
              {columns.map((col, j) => (
                <span key={j} className={`los-mini-table__cell ${j === 0 ? 'los-mini-table__cell--primary' : ''}`}>
                  {item[col.key] || '-'}
                </span>
              ))}
              <ArrowUpRight size={14} className="los-mini-table__arrow" />
            </button>
          ))}
        </div>
      ) : (
        <div className="los-mini-table__empty">
          <Icon size={24} />
          <p>{emptyMessage || `Aucun ${title.toLowerCase()}`}</p>
          <Link to={`${linkTo}/new`} className="los-mini-table__create">
            <Plus size={14} />
            Créer
          </Link>
        </div>
      )}
    </div>
  );
};

// ============== DATABASE STATUS ==============
const DatabaseStatus = ({ connected }) => (
  <div className="los-db-status" data-testid="db-status">
    <div className="los-db-status__header">
      <Database size={16} />
      <span>Base de données</span>
    </div>
    <div className={`los-db-status__indicator ${connected ? 'los-db-status__indicator--online' : ''}`}>
      {connected ? (
        <>
          <CheckCircle size={14} />
          <span>Opérationnel</span>
        </>
      ) : (
        <>
          <AlertCircle size={14} />
          <span>Hors ligne</span>
        </>
      )}
    </div>
  </div>
);

// ============== MAIN DASHBOARD ==============
export const DashboardHome = () => {
  const navigate = useNavigate();
  const { token } = useAuth();
  const [stats, setStats] = useState(null);
  const [artists, setArtists] = useState([]);
  const [projects, setProjects] = useState([]);
  const [documents, setDocuments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [dbConnected, setDbConnected] = useState(false);

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const headers = token ? { Authorization: `Bearer ${token}` } : {};
      
      const [statsRes, artistsRes, projectsRes, docsRes, dbRes] = await Promise.all([
        axios.get(`${API}/api/dashboard/stats`, { headers }),
        axios.get(`${API}/api/artists`, { headers }),
        axios.get(`${API}/api/projects`, { headers }),
        axios.get(`${API}/api/documents`, { headers }),
        axios.get(`${API}/api/db/test`, { headers })
      ]);
      
      setStats(statsRes.data);
      setArtists(artistsRes.data);
      setProjects(projectsRes.data);
      setDocuments(docsRes.data);
      setDbConnected(dbRes.data?.db_connected || false);
    } catch (err) {
      console.error("Failed to fetch dashboard data:", err);
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  // Loading State
  if (loading) {
    return (
      <div className="los-dashboard los-dashboard--loading" data-testid="dashboard-loading">
        <div className="los-dashboard__loader">
          <Loader2 className="los-dashboard__spinner" />
          <span>Chargement du tableau de bord...</span>
        </div>
      </div>
    );
  }

  return (
    <div className="los-dashboard" data-testid="dashboard">
      {/* Page Header */}
      <div className="los-dashboard__header">
        <div className="los-dashboard__title-group">
          <h1 className="los-dashboard__title">Tableau de bord</h1>
          <p className="los-dashboard__subtitle">Vue d'ensemble de votre label</p>
        </div>
        <DatabaseStatus connected={dbConnected} />
      </div>

      {/* Stats Row */}
      <div className="los-dashboard__stats">
        <StatCard 
          icon={Music} 
          label="Artistes" 
          value={stats?.total_artists || 0} 
          to="/artists" 
        />
        <StatCard 
          icon={FolderKanban} 
          label="Projets" 
          value={stats?.total_projects || 0} 
          to="/projects" 
        />
        <StatCard 
          icon={Handshake} 
          label="Partenaires" 
          value={stats?.total_partners || 0} 
          to="/partners" 
        />
        <StatCard 
          icon={FileText} 
          label="Documents" 
          value={stats?.total_documents || 0} 
          to="/documents" 
        />
      </div>

      {/* Activity Section */}
      <div className="los-dashboard__section">
        <div className="los-dashboard__section-header">
          <div className="los-dashboard__section-title">
            <Clock size={16} />
            <h2>Activité récente</h2>
          </div>
          <Link to="/activity" className="los-dashboard__section-link">
            Voir plus <ChevronRight size={14} />
          </Link>
        </div>
        
        <div className="los-dashboard__activity">
          {stats?.recent_activity?.length > 0 ? (
            stats.recent_activity.slice(0, 5).map((item, i) => (
              <ActivityItem
                key={i}
                action={item.action === 'created' ? 'Créé' : item.action}
                type={item.type}
                name={item.name}
                time="Récemment"
                onClick={() => {
                  if (item.type === 'artist') navigate('/artists');
                  else if (item.type === 'project') navigate('/projects');
                  else navigate('/');
                }}
              />
            ))
          ) : (
            <div className="los-dashboard__activity-empty">
              <Activity size={24} />
              <p>Aucune activité récente</p>
            </div>
          )}
        </div>
      </div>

      {/* Tables Grid */}
      <div className="los-dashboard__grid">
        <MiniTable 
          title="Artistes" 
          icon={Music} 
          data={artists}
          columns={[
            { key: 'stage_name', label: 'Nom' },
            { key: 'main_genre', label: 'Genre' }
          ]}
          linkTo="/artists"
          emptyMessage="Créez votre premier artiste"
        />
        <MiniTable 
          title="Projets" 
          icon={FolderKanban} 
          data={projects}
          columns={[
            { key: 'title', label: 'Titre' },
            { key: 'status', label: 'Statut' }
          ]}
          linkTo="/projects"
          emptyMessage="Lancez votre premier projet"
        />
        <MiniTable 
          title="Documents" 
          icon={FileText} 
          data={documents}
          columns={[
            { key: 'title', label: 'Titre' },
            { key: 'status', label: 'Statut' }
          ]}
          linkTo="/documents"
          emptyMessage="Ajoutez vos premiers documents"
        />
      </div>

      {/* Music Industry News */}
      <div className="los-dashboard__section" style={{ marginTop: '2rem' }}>
        <MusicNewsWidget maxItems={6} />
      </div>
    </div>
  );
};

export default DashboardHome;
