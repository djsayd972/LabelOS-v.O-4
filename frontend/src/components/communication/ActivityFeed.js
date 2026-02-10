// LabelOS V3 - Activity Feed Component
// Real-time activity stream for workspace
// NON-DESTRUCTIVE: New component

import { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../Auth';
import { 
  Activity, MessageSquare, CheckCircle, UserPlus, Edit, 
  Trash2, Upload, AtSign, Clock, RefreshCw, Filter
} from 'lucide-react';
import './ActivityFeed.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

// Activity type icons
const ACTIVITY_ICONS = {
  comment: MessageSquare,
  status_change: CheckCircle,
  assignment: UserPlus,
  creation: Activity,
  update: Edit,
  deletion: Trash2,
  approval: CheckCircle,
  upload: Upload,
  mention: AtSign
};

// Activity type colors
const ACTIVITY_COLORS = {
  comment: 'blue',
  status_change: 'green',
  assignment: 'purple',
  creation: 'teal',
  update: 'orange',
  deletion: 'red',
  approval: 'green',
  upload: 'blue',
  mention: 'yellow'
};

// Single activity item
const ActivityItem = ({ activity, onClick }) => {
  const Icon = ACTIVITY_ICONS[activity.activity_type] || Activity;
  const color = ACTIVITY_COLORS[activity.activity_type] || 'gray';
  const timeAgo = formatTimeAgo(activity.created_at);

  return (
    <div 
      className={`activity-item ${color}`} 
      onClick={() => onClick && onClick(activity)}
      data-testid={`activity-${activity.id}`}
    >
      <div className={`activity-icon ${color}`}>
        <Icon size={16} />
      </div>
      <div className="activity-content">
        <p className="activity-description">
          <strong>{activity.actor_name}</strong> {activity.description}
        </p>
        {activity.metadata?.preview && (
          <p className="activity-preview">"{activity.metadata.preview}"</p>
        )}
        <span className="activity-meta">
          <Clock size={12} /> {timeAgo}
          {activity.entity_type && (
            <span className="entity-type">{translateEntityType(activity.entity_type)}</span>
          )}
        </span>
      </div>
    </div>
  );
};

// Main Activity Feed component
export const ActivityFeed = ({ 
  entityType = null, 
  entityId = null, 
  title = "Activité",
  limit = 30,
  showHeader = true,
  compact = false
}) => {
  const { token } = useAuth();
  const [activities, setActivities] = useState([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [filter, setFilter] = useState('all'); // all, comments, changes

  // Fetch activities
  const fetchActivities = useCallback(async (showRefresh = false) => {
    if (showRefresh) setRefreshing(true);
    else setLoading(true);

    try {
      let url;
      if (entityType && entityId) {
        url = `${API_URL}/api/communication/activity/${entityType}/${entityId}?limit=${limit}`;
      } else {
        url = `${API_URL}/api/communication/activity/workspace?limit=${limit}`;
      }

      const res = await fetch(url, {
        headers: { 'Authorization': `Bearer ${token}` }
      });

      if (!res.ok) throw new Error('Failed to load activity');

      const data = await res.json();
      setActivities(data.activities || []);
    } catch (err) {
      console.error('Failed to fetch activities:', err);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, [entityType, entityId, token, limit]);

  useEffect(() => {
    fetchActivities();
  }, [fetchActivities]);

  // Filter activities
  const filteredActivities = activities.filter(a => {
    if (filter === 'all') return true;
    if (filter === 'comments') return a.activity_type === 'comment';
    if (filter === 'changes') return ['status_change', 'update', 'creation'].includes(a.activity_type);
    return true;
  });

  const handleActivityClick = (activity) => {
    // Could navigate to the entity
    console.log('Activity clicked:', activity);
  };

  if (loading) {
    return (
      <div className={`activity-feed ${compact ? 'compact' : ''} loading`}>
        <div className="loading-text">Chargement...</div>
      </div>
    );
  }

  return (
    <div className={`activity-feed ${compact ? 'compact' : ''}`} data-testid="activity-feed">
      {showHeader && (
        <div className="feed-header">
          <div className="header-left">
            <Activity size={18} />
            <h3>{title}</h3>
          </div>
          <div className="header-actions">
            {/* Filter dropdown */}
            <select 
              value={filter} 
              onChange={(e) => setFilter(e.target.value)}
              className="filter-select"
            >
              <option value="all">Tout</option>
              <option value="comments">Commentaires</option>
              <option value="changes">Modifications</option>
            </select>
            
            <button 
              onClick={() => fetchActivities(true)} 
              disabled={refreshing}
              className="refresh-btn"
            >
              <RefreshCw size={16} className={refreshing ? 'spin' : ''} />
            </button>
          </div>
        </div>
      )}

      <div className="activities-list">
        {filteredActivities.length === 0 ? (
          <div className="no-activity">
            <Activity size={24} />
            <p>Aucune activité</p>
          </div>
        ) : (
          filteredActivities.map(activity => (
            <ActivityItem
              key={activity.id}
              activity={activity}
              onClick={handleActivityClick}
            />
          ))
        )}
      </div>
    </div>
  );
};

// Mini activity feed for sidebar/cockpit
export const MiniActivityFeed = ({ limit = 5 }) => {
  return (
    <ActivityFeed 
      limit={limit} 
      showHeader={false} 
      compact={true}
    />
  );
};

// Helper: format time ago
function formatTimeAgo(dateString) {
  const date = new Date(dateString);
  const now = new Date();
  const diff = Math.floor((now - date) / 1000);

  if (diff < 60) return 'À l\'instant';
  if (diff < 3600) return `Il y a ${Math.floor(diff / 60)} min`;
  if (diff < 86400) return `Il y a ${Math.floor(diff / 3600)} h`;
  if (diff < 604800) return `Il y a ${Math.floor(diff / 86400)} j`;
  
  return date.toLocaleDateString('fr-FR', { day: 'numeric', month: 'short' });
}

// Helper: translate entity type
function translateEntityType(type) {
  const translations = {
    release: 'Release',
    task: 'Tâche',
    project: 'Projet',
    document: 'Document',
    artist: 'Artiste'
  };
  return translations[type] || type;
}

export default ActivityFeed;
