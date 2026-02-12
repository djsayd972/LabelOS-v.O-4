// LabelOS V3 - Notifications Center Component
// Phase 6: Communication Core - Bell icon with dropdown for notifications
// Uses /api/comm/* endpoints

import { useState, useEffect, useRef } from 'react';
import { useAuth } from '../Auth';
import { useNavigate } from 'react-router-dom';
import { 
  Bell, Check, CheckCheck, MessageSquare, UserPlus, 
  AlertCircle, Clock, X, AtSign, FileText, DollarSign
} from 'lucide-react';
import './NotificationsCenter.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

// Notification type icons mapping to Phase 6 types
const NOTIF_ICONS = {
  mention: AtSign,
  task_assigned: UserPlus,
  task_completed: Check,
  approval_requested: AlertCircle,
  approval_granted: Check,
  expense_submitted: DollarSign,
  expense_approved: DollarSign,
  budget_alert: AlertCircle,
  join_request: UserPlus,
  service_note: FileText,
  system_alert: Bell,
  default: Bell
};

// Single notification item
const NotificationItem = ({ notification, onRead, onClick }) => {
  const Icon = NOTIF_ICONS[notification.type] || NOTIF_ICONS.default;
  const timeAgo = formatTimeAgo(notification.created_at);

  return (
    <div 
      className={`notification-item ${notification.read ? 'read' : 'unread'} priority-${notification.priority || 'normal'}`}
      onClick={() => onClick(notification)}
      data-testid={`notification-item-${notification.id}`}
    >
      <div className="notif-icon">
        <Icon size={16} />
      </div>
      <div className="notif-content">
        <p className="notif-title">{notification.title}</p>
        <p className="notif-message">{notification.message}</p>
        <span className="notif-time">
          <Clock size={12} /> {timeAgo}
        </span>
      </div>
      {!notification.read && (
        <button 
          className="mark-read-btn"
          onClick={(e) => { e.stopPropagation(); onRead(notification.id); }}
          title="Marquer comme lu"
        >
          <Check size={14} />
        </button>
      )}
    </div>
  );
};

// Main Notifications Center component
export const NotificationsCenter = () => {
  const { token } = useAuth();
  const navigate = useNavigate();
  const [isOpen, setIsOpen] = useState(false);
  const [notifications, setNotifications] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [loading, setLoading] = useState(false);
  const dropdownRef = useRef(null);

  // Fetch notifications from Phase 6 Communication Core
  const fetchNotifications = async () => {
    try {
      const res = await fetch(`${API_URL}/api/comm/notifications?limit=20`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });

      if (res.ok) {
        const data = await res.json();
        setNotifications(data.notifications || []);
        setUnreadCount(data.unread_count || 0);
      }
    } catch (err) {
      console.error('Failed to fetch notifications:', err);
    }
  };

  // Fetch notification count separately (for real-time badge updates)
  const fetchNotificationCount = async () => {
    try {
      const res = await fetch(`${API_URL}/api/comm/notifications/count`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (res.ok) {
        const data = await res.json();
        setUnreadCount(data.unread || 0);
      }
    } catch (err) {
      console.error('Failed to fetch notification count:', err);
    }
  };

  // Load on mount and periodically
  useEffect(() => {
    if (token) {
      fetchNotifications();
      fetchNotificationCount();
    }
    const interval = setInterval(fetchNotificationCount, 30000); // Every 30 seconds
    return () => clearInterval(interval);
  }, [token]);

  // Close dropdown on outside click
  useEffect(() => {
    const handleClickOutside = (e) => {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target)) {
        setIsOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  // Mark notification as read (Phase 6 API uses notification_ids array)
  const markAsRead = async (notificationId) => {
    try {
      await fetch(`${API_URL}/api/comm/notifications/mark-read`, {
        method: 'POST',
        headers: { 
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ notification_ids: [notificationId] })
      });

      setNotifications(prev => 
        prev.map(n => n.id === notificationId ? { ...n, read: true } : n)
      );
      setUnreadCount(prev => Math.max(0, prev - 1));
    } catch (err) {
      console.error('Failed to mark as read:', err);
    }
  };

  // Mark all as read
  const markAllAsRead = async () => {
    try {
      await fetch(`${API_URL}/api/comm/notifications/mark-read`, {
        method: 'POST',
        headers: { 
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ mark_all: true })
      });

      setNotifications(prev => prev.map(n => ({ ...n, read: true })));
      setUnreadCount(0);
    } catch (err) {
      console.error('Failed to mark all as read:', err);
    }
  };

  // Handle notification click - navigate to linked resource
  const handleNotificationClick = (notification) => {
    if (!notification.read) {
      markAsRead(notification.id);
    }

    // Navigate to linked resource if available
    if (notification.link) {
      navigate(notification.link);
      setIsOpen(false);
      return;
    }

    // Navigate to entity if available (Phase 6 uses resource_type/resource_id)
    if (notification.resource_type && notification.resource_id) {
      const entityPath = getEntityPath(notification.resource_type, notification.resource_id);
      if (entityPath) {
        navigate(entityPath);
        setIsOpen(false);
      }
    }
  };

  return (
    <div className="notifications-center" ref={dropdownRef}>
      <button 
        className="notif-trigger" 
        onClick={() => setIsOpen(!isOpen)}
        data-testid="notifications-btn"
      >
        <Bell size={20} />
        {unreadCount > 0 && (
          <span className="notif-badge">{unreadCount > 9 ? '9+' : unreadCount}</span>
        )}
      </button>

      {isOpen && (
        <div className="notif-dropdown" data-testid="notifications-dropdown">
          <div className="dropdown-header">
            <h4>Notifications</h4>
            {unreadCount > 0 && (
              <button onClick={markAllAsRead} className="mark-all-btn">
                <CheckCheck size={14} /> Tout marquer lu
              </button>
            )}
          </div>

          <div className="notifications-list">
            {notifications.length === 0 ? (
              <div className="no-notifications">
                <Bell size={24} />
                <p>Aucune notification</p>
              </div>
            ) : (
              notifications.map(notif => (
                <NotificationItem
                  key={notif.id}
                  notification={notif}
                  onRead={markAsRead}
                  onClick={handleNotificationClick}
                />
              ))
            )}
          </div>
        </div>
      )}
    </div>
  );
};

// Helper: format time ago
function formatTimeAgo(dateString) {
  const date = new Date(dateString);
  const now = new Date();
  const diff = Math.floor((now - date) / 1000);

  if (diff < 60) return 'À l\'instant';
  if (diff < 3600) return `${Math.floor(diff / 60)} min`;
  if (diff < 86400) return `${Math.floor(diff / 3600)} h`;
  if (diff < 604800) return `${Math.floor(diff / 86400)} j`;
  
  return date.toLocaleDateString('fr-FR', { day: 'numeric', month: 'short' });
}

// Helper: get entity path
function getEntityPath(entityType, entityId) {
  const paths = {
    release: `/pms/releases/${entityId}`,
    task: `/pms/tasks/${entityId}`,
    project: `/projects/${entityId}`,
    document: `/legal-vault/${entityId}`,
    artist: `/artists/${entityId}`
  };
  return paths[entityType] || null;
}

export default NotificationsCenter;
