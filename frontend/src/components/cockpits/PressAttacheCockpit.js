// LabelOS V3 - Press Attaché Cockpit
// Media relations, press coverage, PR campaigns
// Role: PRESS_ATTACHE

import { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../Auth';
import { CockpitAssistantV2 } from './CockpitAssistantV2';
import MusicNewsWidget from '../dashboard/MusicNewsWidget';
import './CockpitAssistantV2.css';
import { 
  Newspaper, Mic, Radio, Tv, Globe, Mail,
  Calendar, TrendingUp, Users, FileText,
  Send, Clock, CheckCircle, AlertCircle,
  ExternalLink, MessageSquare, BarChart3
} from 'lucide-react';
import './CockpitStyles.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

// Press Contact Card
const PressContactCard = ({ contact, onContact }) => (
  <div className="press-contact-card" data-testid="press-contact-card">
    <div className="contact-avatar">
      {contact.name?.charAt(0).toUpperCase() || 'P'}
    </div>
    <div className="contact-info">
      <h4>{contact.name}</h4>
      <p className="contact-outlet">{contact.outlet}</p>
      <span className="contact-type">{contact.type}</span>
    </div>
    <button className="btn-contact" onClick={() => onContact(contact)}>
      <Mail size={16} />
    </button>
  </div>
);

// Press Coverage Item
const CoverageItem = ({ coverage }) => {
  const iconMap = {
    print: Newspaper,
    radio: Radio,
    tv: Tv,
    web: Globe
  };
  const Icon = iconMap[coverage.type] || Globe;

  return (
    <div className="coverage-item" data-testid="coverage-item">
      <div className="coverage-icon">
        <Icon size={20} />
      </div>
      <div className="coverage-content">
        <h4>{coverage.title}</h4>
        <p className="coverage-outlet">{coverage.outlet}</p>
        <span className="coverage-date">
          {new Date(coverage.date).toLocaleDateString('fr-FR')}
        </span>
      </div>
      {coverage.url && (
        <a href={coverage.url} target="_blank" rel="noopener noreferrer" className="coverage-link">
          <ExternalLink size={16} />
        </a>
      )}
    </div>
  );
};

// Campaign Card
const CampaignCard = ({ campaign }) => (
  <div className="campaign-card" data-testid="campaign-card">
    <div className="campaign-header">
      <h4>{campaign.name}</h4>
      <span className={`campaign-status ${campaign.status?.toLowerCase()}`}>
        {campaign.status === 'active' ? 'En cours' : 
         campaign.status === 'planned' ? 'Planifié' : 'Terminé'}
      </span>
    </div>
    <p className="campaign-artist">{campaign.artist_name}</p>
    <div className="campaign-stats">
      <div className="stat">
        <Send size={14} />
        <span>{campaign.emails_sent || 0}</span>
      </div>
      <div className="stat">
        <Newspaper size={14} />
        <span>{campaign.coverage_count || 0}</span>
      </div>
    </div>
    <div className="campaign-progress">
      <div 
        className="progress-bar" 
        style={{ width: `${campaign.progress || 0}%` }}
      />
    </div>
  </div>
);

// Main Cockpit Component
export const PressAttacheCockpit = () => {
  const navigate = useNavigate();
  const { user } = useAuth();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  
  // Data states
  const [campaigns, setCampaigns] = useState([]);
  const [recentCoverage, setRecentCoverage] = useState([]);
  const [pressContacts, setPressContacts] = useState([]);
  const [stats, setStats] = useState({
    total_coverage: 0,
    pending_pitches: 0,
    active_campaigns: 0,
    contacts_count: 0
  });
  const [upcomingEvents, setUpcomingEvents] = useState([]);

  // Auth headers
  const getAuthHeaders = useCallback(() => {
    const token = localStorage.getItem('labelos_token');
    return {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`
    };
  }, []);

  // Fetch data
  useEffect(() => {
    let isMounted = true;

    const fetchPressData = async () => {
      setLoading(true);
      try {
        // Fetch press stats
        const statsRes = await fetch(`${API_URL}/api/press/stats`, {
          headers: getAuthHeaders()
        });
        
        if (!isMounted) return;
        
        if (statsRes.ok) {
          const statsData = await statsRes.json();
          setStats(statsData);
        }

        // Fetch active campaigns
        const campaignsRes = await fetch(`${API_URL}/api/press/campaigns?status=active&limit=5`, {
          headers: getAuthHeaders()
        });
        
        if (!isMounted) return;
        
        if (campaignsRes.ok) {
          const campaignsData = await campaignsRes.json();
          setCampaigns(campaignsData.campaigns || []);
        }

        // Fetch recent coverage
        const coverageRes = await fetch(`${API_URL}/api/press/coverage?limit=10`, {
          headers: getAuthHeaders()
        });
        
        if (!isMounted) return;
        
        if (coverageRes.ok) {
          const coverageData = await coverageRes.json();
          setRecentCoverage(coverageData.coverage || []);
        }

        // Fetch press contacts
        const contactsRes = await fetch(`${API_URL}/api/press/contacts?limit=8`, {
          headers: getAuthHeaders()
        });
        
        if (!isMounted) return;
        
        if (contactsRes.ok) {
          const contactsData = await contactsRes.json();
          setPressContacts(contactsData.contacts || []);
        }

        // Fetch upcoming press events
        const eventsRes = await fetch(`${API_URL}/api/press/events?upcoming=true&limit=5`, {
          headers: getAuthHeaders()
        });
        
        if (!isMounted) return;
        
        if (eventsRes.ok) {
          const eventsData = await eventsRes.json();
          setUpcomingEvents(eventsData.events || []);
        }

      } catch (err) {
        if (isMounted) {
          console.error('Error fetching press data:', err);
          setError('Erreur lors du chargement des données presse');
        }
      } finally {
        if (isMounted) setLoading(false);
      }
    };

    fetchPressData();

    return () => {
      isMounted = false;
    };
  }, [getAuthHeaders]);

  const handleContactPress = (contact) => {
    // Open email client or contact modal
    window.location.href = `mailto:${contact.email}?subject=LabelOS - ${user?.workspace_name || 'Label'}`;
  };

  if (loading) {
    return (
      <div className="cockpit-loading" data-testid="press-cockpit-loading">
        <div className="loading-spinner" />
        <p>Chargement du cockpit presse...</p>
      </div>
    );
  }

  return (
    <div className="cockpit press-attache-cockpit" data-testid="press-attache-cockpit">
      {/* Header */}
      <header className="cockpit-header">
        <div className="header-content">
          <div className="header-icon">
            <Mic size={28} />
          </div>
          <div className="header-text">
            <h1>Cockpit Presse</h1>
            <p>Relations médias et couverture presse</p>
          </div>
        </div>
        <div className="header-actions">
          <button 
            className="btn-primary"
            onClick={() => navigate('/press/campaign/new')}
            data-testid="new-campaign-btn"
          >
            <Send size={18} />
            Nouvelle Campagne
          </button>
        </div>
      </header>

      {/* Error display */}
      {error && (
        <div className="cockpit-error" data-testid="cockpit-error">
          <AlertCircle size={18} />
          <span>{error}</span>
          <button onClick={() => setError(null)}>×</button>
        </div>
      )}

      {/* Stats Grid */}
      <section className="cockpit-stats" data-testid="press-stats">
        <div className="stat-card">
          <div className="stat-icon coverage">
            <Newspaper size={22} />
          </div>
          <div className="stat-content">
            <span className="stat-value">{stats.total_coverage}</span>
            <span className="stat-label">Couvertures</span>
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-icon campaigns">
            <Send size={22} />
          </div>
          <div className="stat-content">
            <span className="stat-value">{stats.active_campaigns}</span>
            <span className="stat-label">Campagnes actives</span>
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-icon pitches">
            <Clock size={22} />
          </div>
          <div className="stat-content">
            <span className="stat-value">{stats.pending_pitches}</span>
            <span className="stat-label">Pitches en attente</span>
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-icon contacts">
            <Users size={22} />
          </div>
          <div className="stat-content">
            <span className="stat-value">{stats.contacts_count}</span>
            <span className="stat-label">Contacts presse</span>
          </div>
        </div>
      </section>

      {/* Main Content Grid */}
      <div className="cockpit-content">
        {/* Active Campaigns */}
        <section className="cockpit-section campaigns-section">
          <div className="section-header">
            <h2><Send size={20} /> Campagnes Actives</h2>
            <button 
              className="btn-text" 
              onClick={() => navigate('/press/campaigns')}
            >
              Voir tout
            </button>
          </div>
          <div className="campaigns-grid">
            {campaigns.length > 0 ? (
              campaigns.map(campaign => (
                <CampaignCard key={campaign.id} campaign={campaign} />
              ))
            ) : (
              <div className="empty-state">
                <Send size={32} />
                <p>Aucune campagne active</p>
                <button 
                  className="btn-secondary"
                  onClick={() => navigate('/press/campaign/new')}
                >
                  Créer une campagne
                </button>
              </div>
            )}
          </div>
        </section>

        {/* Recent Coverage */}
        <section className="cockpit-section coverage-section">
          <div className="section-header">
            <h2><Newspaper size={20} /> Couverture Récente</h2>
            <button 
              className="btn-text"
              onClick={() => navigate('/press/coverage')}
            >
              Voir tout
            </button>
          </div>
          <div className="coverage-list">
            {recentCoverage.length > 0 ? (
              recentCoverage.slice(0, 5).map(coverage => (
                <CoverageItem key={coverage.id} coverage={coverage} />
              ))
            ) : (
              <div className="empty-state">
                <Newspaper size={32} />
                <p>Aucune couverture récente</p>
              </div>
            )}
          </div>
        </section>

        {/* Press Contacts */}
        <section className="cockpit-section contacts-section">
          <div className="section-header">
            <h2><Users size={20} /> Contacts Presse</h2>
            <button 
              className="btn-text"
              onClick={() => navigate('/press/contacts')}
            >
              Gérer
            </button>
          </div>
          <div className="contacts-grid">
            {pressContacts.length > 0 ? (
              pressContacts.slice(0, 6).map(contact => (
                <PressContactCard 
                  key={contact.id} 
                  contact={contact}
                  onContact={handleContactPress}
                />
              ))
            ) : (
              <div className="empty-state">
                <Users size={32} />
                <p>Aucun contact presse</p>
                <button 
                  className="btn-secondary"
                  onClick={() => navigate('/press/contacts/new')}
                >
                  Ajouter un contact
                </button>
              </div>
            )}
          </div>
        </section>

        {/* Upcoming Events */}
        <section className="cockpit-section events-section">
          <div className="section-header">
            <h2><Calendar size={20} /> Événements à venir</h2>
            <button 
              className="btn-text"
              onClick={() => navigate('/planning')}
            >
              Planning
            </button>
          </div>
          <div className="events-list">
            {upcomingEvents.length > 0 ? (
              upcomingEvents.map(event => (
                <div key={event.id} className="event-item">
                  <div className="event-date">
                    <span className="day">
                      {new Date(event.date).getDate()}
                    </span>
                    <span className="month">
                      {new Date(event.date).toLocaleDateString('fr-FR', { month: 'short' })}
                    </span>
                  </div>
                  <div className="event-content">
                    <h4>{event.title}</h4>
                    <p>{event.type}</p>
                  </div>
                </div>
              ))
            ) : (
              <div className="empty-state small">
                <Calendar size={24} />
                <p>Aucun événement prévu</p>
              </div>
            )}
          </div>
        </section>
      </div>

      {/* Music Industry News */}
      <section className="cockpit-section full-width" style={{ marginTop: '1.5rem' }}>
        <MusicNewsWidget maxItems={8} />
      </section>

      {/* AI Assistant */}
      <CockpitAssistantV2 
        context="press"
        placeholder="Demandez de l'aide pour vos relations presse..."
      />
    </div>
  );
};

export default PressAttacheCockpit;
