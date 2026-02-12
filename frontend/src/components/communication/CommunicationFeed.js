// LabelOS Phase 6 - Communication Feed Component
// Unified feed: notifications + activity + service notes
// Uses /api/comm/* endpoints

import { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../Auth';
import { 
  Bell, Activity, FileText, AtSign, Clock, Pin, 
  AlertCircle, Check, Filter, RefreshCw, ChevronDown
} from 'lucide-react';
import './CommunicationFeed.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

// Feed type icons
const FEED_ICONS = {
  notification: Bell,
  activity: Activity,
  service_note: FileText,
  mention: AtSign
};

// Priority colors
const PRIORITY_COLORS = {
  critical: '#ef4444',
  high: '#f97316',
  normal: '#3b82f6',
  low: '#6b7280'
};

// Format time ago
function formatTimeAgo(dateString) {
  const date = new Date(dateString);
  const now = new Date();
  const diff = Math.floor((now - date) / 1000);

  if (diff < 60) return "À l'instant";
  if (diff < 3600) return `${Math.floor(diff / 60)} min`;
  if (diff < 86400) return `${Math.floor(diff / 3600)} h`;
  if (diff < 604800) return `${Math.floor(diff / 86400)} j`;
  
  return date.toLocaleDateString('fr-FR', { day: 'numeric', month: 'short' });
}

// Feed Item Component
const FeedItem = ({ item, onAcknowledge }) => {
  const Icon = FEED_ICONS[item.feed_type] || Bell;
  const timeAgo = formatTimeAgo(item.timestamp);
  const data = item.data || {};
  const priority = data.priority || 'normal';

  // Service Note specific rendering
  if (item.feed_type === 'service_note') {
    return (
      <div className={`feed-item service-note priority-${priority}`} data-testid={`feed-item-${item.id}`}>
        <div className="feed-icon" style={{ backgroundColor: `${PRIORITY_COLORS[priority]}15` }}>
          <FileText size={18} color={PRIORITY_COLORS[priority]} />
        </div>
        <div className="feed-content">
          <div className="feed-header">
            {data.pinned && <Pin size={14} className="pin-icon" />}
            <span className="feed-title">{data.title}</span>
            <span className={`priority-badge ${priority}`}>{priority.toUpperCase()}</span>
          </div>
          <p className="feed-message">{data.content}</p>
          <div className="feed-meta">
            <span className="feed-author">{data.author_name || 'Admin'}</span>
            <span className="feed-time"><Clock size={12} /> {timeAgo}</span>
            {data.tags?.length > 0 && (
              <div className="feed-tags">
                {data.tags.map(tag => <span key={tag} className="tag">#{tag}</span>)}
              </div>
            )}
          </div>
          {data.requires_acknowledgment && !data.acknowledged && (
            <button 
              className="acknowledge-btn"
              onClick={() => onAcknowledge(item.id)}
            >
              <Check size={14} /> Accusé de réception
            </button>
          )}
          {data.acknowledged && (
            <span className="acknowledged-badge">
              <Check size={12} /> Lu
            </span>
          )}
        </div>
      </div>
    );
  }

  // Activity feed item
  if (item.feed_type === 'activity') {
    return (
      <div className="feed-item activity" data-testid={`feed-item-${item.id}`}>
        <div className="feed-icon activity-icon">
          <Activity size={18} />
        </div>
        <div className="feed-content">
          <p className="feed-message">{data.description || data.event_type}</p>
          <div className="feed-meta">
            <span className="feed-author">{data.user_name || 'Système'}</span>
            <span className="feed-time"><Clock size={12} /> {timeAgo}</span>
          </div>
        </div>
      </div>
    );
  }

  // Notification item
  return (
    <div className={`feed-item notification ${data.read ? 'read' : 'unread'} priority-${priority}`} data-testid={`feed-item-${item.id}`}>
      <div className="feed-icon" style={{ backgroundColor: `${PRIORITY_COLORS[priority]}15` }}>
        <Icon size={18} color={PRIORITY_COLORS[priority]} />
      </div>
      <div className="feed-content">
        <span className="feed-title">{data.title}</span>
        <p className="feed-message">{data.message}</p>
        <div className="feed-meta">
          <span className="feed-time"><Clock size={12} /> {timeAgo}</span>
          {!data.read && <span className="unread-badge">Non lu</span>}
        </div>
      </div>
    </div>
  );
};

// Main Communication Feed Component
export const CommunicationFeed = ({ 
  showFilters = true, 
  maxItems = 50,
  autoRefresh = true,
  refreshInterval = 60000,
  className = ''
}) => {
  const { token } = useAuth();
  const [feed, setFeed] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [unreadCount, setUnreadCount] = useState(0);
  const [selectedTypes, setSelectedTypes] = useState(['notification', 'activity', 'service_note']);
  const [showTypeFilter, setShowTypeFilter] = useState(false);

  // Fetch feed data
  const fetchFeed = useCallback(async () => {
    if (!token) return;
    
    try {
      const typesParam = selectedTypes.join(',');
      const res = await fetch(
        `${API_URL}/api/comm/feed?types=${typesParam}&limit=${maxItems}`, 
        { headers: { 'Authorization': `Bearer ${token}` } }
      );

      if (res.ok) {
        const data = await res.json();
        setFeed(data.feed || []);
        setUnreadCount(data.unread_count || 0);
        setError(null);
      } else {
        throw new Error('Failed to fetch feed');
      }
    } catch (err) {
      console.error('Feed fetch error:', err);
      setError('Impossible de charger le fil d\'actualité');
    } finally {
      setLoading(false);
    }
  }, [token, selectedTypes, maxItems]);

  // Initial fetch and auto-refresh
  useEffect(() => {
    fetchFeed();
    
    if (autoRefresh) {
      const interval = setInterval(fetchFeed, refreshInterval);
      return () => clearInterval(interval);
    }
  }, [fetchFeed, autoRefresh, refreshInterval]);

  // Acknowledge service note
  const handleAcknowledge = async (noteId) => {
    try {
      const res = await fetch(`${API_URL}/api/comm/service-notes/${noteId}/acknowledge`, {
        method: 'POST',
        headers: { 'Authorization': `Bearer ${token}` }
      });

      if (res.ok) {
        // Update local state
        setFeed(prev => prev.map(item => {
          if (item.id === noteId && item.feed_type === 'service_note') {
            return { ...item, data: { ...item.data, acknowledged: true } };
          }
          return item;
        }));
      }
    } catch (err) {
      console.error('Acknowledge error:', err);
    }
  };

  // Toggle type filter
  const toggleTypeFilter = (type) => {
    setSelectedTypes(prev => {
      if (prev.includes(type)) {
        return prev.filter(t => t !== type);
      }
      return [...prev, type];
    });
  };

  if (loading) {
    return (
      <div className={`communication-feed loading ${className}`}>
        <div className="feed-loader">
          <RefreshCw className="spin" size={24} />
          <span>Chargement...</span>
        </div>
      </div>
    );
  }

  return (
    <div className={`communication-feed ${className}`} data-testid="communication-feed">
      {/* Header with filters */}
      {showFilters && (
        <div className="feed-header">
          <div className="header-left">
            <h3>Fil d'actualité</h3>
            {unreadCount > 0 && (
              <span className="unread-count">{unreadCount} non lu{unreadCount > 1 ? 's' : ''}</span>
            )}
          </div>
          <div className="header-actions">
            <button 
              className="refresh-btn" 
              onClick={fetchFeed}
              title="Actualiser"
            >
              <RefreshCw size={16} />
            </button>
            <div className="filter-dropdown">
              <button 
                className="filter-btn"
                onClick={() => setShowTypeFilter(!showTypeFilter)}
              >
                <Filter size={16} />
                <span>Filtrer</span>
                <ChevronDown size={14} className={showTypeFilter ? 'rotate' : ''} />
              </button>
              {showTypeFilter && (
                <div className="filter-options">
                  <label className={selectedTypes.includes('notification') ? 'active' : ''}>
                    <input 
                      type="checkbox" 
                      checked={selectedTypes.includes('notification')}
                      onChange={() => toggleTypeFilter('notification')}
                    />
                    <Bell size={14} /> Notifications
                  </label>
                  <label className={selectedTypes.includes('activity') ? 'active' : ''}>
                    <input 
                      type="checkbox" 
                      checked={selectedTypes.includes('activity')}
                      onChange={() => toggleTypeFilter('activity')}
                    />
                    <Activity size={14} /> Activité
                  </label>
                  <label className={selectedTypes.includes('service_note') ? 'active' : ''}>
                    <input 
                      type="checkbox" 
                      checked={selectedTypes.includes('service_note')}
                      onChange={() => toggleTypeFilter('service_note')}
                    />
                    <FileText size={14} /> Notes de service
                  </label>
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Error state */}
      {error && (
        <div className="feed-error">
          <AlertCircle size={20} />
          <span>{error}</span>
          <button onClick={fetchFeed}>Réessayer</button>
        </div>
      )}

      {/* Feed content */}
      <div className="feed-list">
        {feed.length === 0 ? (
          <div className="feed-empty">
            <Activity size={32} />
            <p>Aucune actualité pour le moment</p>
          </div>
        ) : (
          feed.map(item => (
            <FeedItem 
              key={item.id} 
              item={item} 
              onAcknowledge={handleAcknowledge}
            />
          ))
        )}
      </div>
    </div>
  );
};

export default CommunicationFeed;
