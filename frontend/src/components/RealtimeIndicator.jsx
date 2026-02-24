// Real-time Connection Status Indicator
// Shows WebSocket connection status and online users

import React, { useState } from 'react';
import { useWebSocket, useOnlinePresence } from './WebSocketContext';
import { Wifi, WifiOff, Users, RefreshCw, Circle } from 'lucide-react';
import './RealtimeIndicator.css';

export const RealtimeIndicator = ({ showOnlineUsers = false, compact = false }) => {
  const { connectionState, isConnected, ConnectionState } = useWebSocket();
  const { onlineUsers } = useOnlinePresence();
  const [showTooltip, setShowTooltip] = useState(false);

  const getStatusConfig = () => {
    switch (connectionState) {
      case ConnectionState.CONNECTED:
        return {
          icon: Wifi,
          color: '#10b981',
          text: 'Temps réel actif',
          pulse: true
        };
      case ConnectionState.CONNECTING:
      case ConnectionState.RECONNECTING:
        return {
          icon: RefreshCw,
          color: '#f59e0b',
          text: 'Connexion...',
          spin: true
        };
      case ConnectionState.ERROR:
        return {
          icon: WifiOff,
          color: '#ef4444',
          text: 'Erreur de connexion',
          pulse: false
        };
      default:
        return {
          icon: WifiOff,
          color: '#6b7280',
          text: 'Hors ligne',
          pulse: false
        };
    }
  };

  const config = getStatusConfig();
  const Icon = config.icon;

  if (compact) {
    return (
      <div 
        className="realtime-indicator realtime-indicator--compact"
        data-testid="realtime-indicator"
        onMouseEnter={() => setShowTooltip(true)}
        onMouseLeave={() => setShowTooltip(false)}
      >
        <div 
          className={`realtime-dot ${config.pulse ? 'realtime-dot--pulse' : ''}`}
          style={{ backgroundColor: config.color }}
        />
        {showTooltip && (
          <div className="realtime-tooltip">
            <span>{config.text}</span>
            {isConnected && onlineUsers.length > 0 && (
              <span className="realtime-tooltip__users">
                <Users size={12} /> {onlineUsers.length} en ligne
              </span>
            )}
          </div>
        )}
      </div>
    );
  }

  return (
    <div 
      className="realtime-indicator"
      data-testid="realtime-indicator"
    >
      <div className="realtime-indicator__status">
        <Icon 
          size={16} 
          style={{ color: config.color }}
          className={config.spin ? 'realtime-spin' : ''}
        />
        <span style={{ color: config.color }}>{config.text}</span>
      </div>
      
      {showOnlineUsers && isConnected && onlineUsers.length > 0 && (
        <div className="realtime-indicator__users">
          <Users size={14} />
          <span>{onlineUsers.length} utilisateur{onlineUsers.length > 1 ? 's' : ''} en ligne</span>
        </div>
      )}
    </div>
  );
};

// Online Users List Component
export const OnlineUsersList = ({ maxDisplay = 5 }) => {
  const { onlineUsers, isConnected } = useOnlinePresence();
  const [expanded, setExpanded] = useState(false);

  if (!isConnected || onlineUsers.length === 0) {
    return null;
  }

  const displayUsers = expanded ? onlineUsers : onlineUsers.slice(0, maxDisplay);
  const remainingCount = onlineUsers.length - maxDisplay;

  return (
    <div className="online-users-list" data-testid="online-users-list">
      <div className="online-users-list__header">
        <Circle size={8} className="online-users-list__dot" />
        <span>{onlineUsers.length} en ligne</span>
      </div>
      
      <div className="online-users-list__users">
        {displayUsers.map((user, index) => (
          <div key={user.user_id || index} className="online-users-list__user">
            <div className="online-users-list__avatar">
              {user.user_id?.charAt(0)?.toUpperCase() || '?'}
            </div>
            <span className="online-users-list__name">
              {user.name || user.email || `User ${index + 1}`}
            </span>
            <Circle size={6} className="online-users-list__status" />
          </div>
        ))}
      </div>
      
      {remainingCount > 0 && !expanded && (
        <button 
          className="online-users-list__more"
          onClick={() => setExpanded(true)}
        >
          +{remainingCount} autres
        </button>
      )}
    </div>
  );
};

// Real-time Notification Toast
export const RealtimeNotification = ({ notification, onDismiss }) => {
  if (!notification) return null;

  const levelStyles = {
    info: { bg: '#3b82f6', icon: '💡' },
    success: { bg: '#10b981', icon: '✅' },
    warning: { bg: '#f59e0b', icon: '⚠️' },
    error: { bg: '#ef4444', icon: '❌' }
  };

  const style = levelStyles[notification.level] || levelStyles.info;

  return (
    <div 
      className="realtime-notification"
      style={{ borderLeftColor: style.bg }}
      data-testid="realtime-notification"
    >
      <span className="realtime-notification__icon">{style.icon}</span>
      <div className="realtime-notification__content">
        <strong>{notification.title}</strong>
        <p>{notification.message}</p>
      </div>
      <button 
        className="realtime-notification__dismiss"
        onClick={onDismiss}
      >
        ×
      </button>
    </div>
  );
};

export default RealtimeIndicator;
