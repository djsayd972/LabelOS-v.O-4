// LabelOS Real-Time Data Hooks
// Easy-to-use hooks for real-time data synchronization

import { useState, useEffect, useCallback, useRef } from 'react';
import { useWebSocket } from './WebSocketContext';

/**
 * Hook for auto-refreshing data when WebSocket updates arrive
 * @param {string} entityType - Type of entity to watch (e.g., 'task', 'release', 'artist')
 * @param {function} fetchFunction - Function to call to refresh data
 * @param {array} dependencies - Additional dependencies for the effect
 */
export const useRealtimeSync = (entityType, fetchFunction, dependencies = []) => {
  const { subscribe, isConnected } = useWebSocket();
  const [lastUpdate, setLastUpdate] = useState(null);
  const [updateCount, setUpdateCount] = useState(0);
  const isMounted = useRef(true);

  useEffect(() => {
    isMounted.current = true;
    return () => {
      isMounted.current = false;
    };
  }, []);

  useEffect(() => {
    if (!isConnected) return;

    // Subscribe to data updates for this entity type
    const unsubscribe = subscribe(`data_update:${entityType}`, (data) => {
      console.log(`[Realtime] ${entityType} update:`, data.action, data.entity_id);
      
      if (isMounted.current) {
        setLastUpdate({
          action: data.action,
          entityId: data.entity_id,
          timestamp: new Date().toISOString()
        });
        setUpdateCount(prev => prev + 1);
        
        // Auto-refresh data
        if (fetchFunction) {
          fetchFunction();
        }
      }
    });

    return () => {
      if (unsubscribe) unsubscribe();
    };
  }, [entityType, subscribe, isConnected, fetchFunction]);

  // Initial fetch
  useEffect(() => {
    if (fetchFunction && isMounted.current) {
      fetchFunction();
    }
  }, [...dependencies]);

  return {
    lastUpdate,
    updateCount,
    isConnected,
    refresh: fetchFunction
  };
};

/**
 * Hook to watch multiple entity types
 * @param {array} entityTypes - Array of entity types to watch
 * @param {function} fetchFunction - Function to call to refresh data
 */
export const useRealtimeSyncMultiple = (entityTypes, fetchFunction) => {
  const { subscribe, isConnected } = useWebSocket();
  const [lastUpdate, setLastUpdate] = useState(null);
  const isMounted = useRef(true);

  useEffect(() => {
    isMounted.current = true;
    return () => {
      isMounted.current = false;
    };
  }, []);

  useEffect(() => {
    if (!isConnected) return;

    const unsubscribers = entityTypes.map(entityType => 
      subscribe(`data_update:${entityType}`, (data) => {
        console.log(`[Realtime] ${entityType} update:`, data.action);
        
        if (isMounted.current) {
          setLastUpdate({
            entityType,
            action: data.action,
            entityId: data.entity_id,
            timestamp: new Date().toISOString()
          });
          
          if (fetchFunction) {
            fetchFunction();
          }
        }
      })
    );

    return () => {
      unsubscribers.forEach(unsub => unsub && unsub());
    };
  }, [entityTypes.join(','), subscribe, isConnected, fetchFunction]);

  return { lastUpdate, isConnected };
};

/**
 * Hook for notifications
 */
export const useRealtimeNotifications = (onNotification) => {
  const { subscribe, isConnected } = useWebSocket();
  const [notifications, setNotifications] = useState([]);

  useEffect(() => {
    if (!isConnected) return;

    const unsubscribe = subscribe('notification', (data) => {
      const notification = {
        id: Date.now(),
        title: data.title,
        message: data.message,
        level: data.level || 'info',
        timestamp: new Date().toISOString(),
        data: data.data
      };

      setNotifications(prev => [notification, ...prev].slice(0, 50));
      
      if (onNotification) {
        onNotification(notification);
      }
    });

    return unsubscribe;
  }, [subscribe, isConnected, onNotification]);

  const clearNotification = useCallback((id) => {
    setNotifications(prev => prev.filter(n => n.id !== id));
  }, []);

  const clearAll = useCallback(() => {
    setNotifications([]);
  }, []);

  return {
    notifications,
    clearNotification,
    clearAll,
    isConnected
  };
};

/**
 * Hook for presence tracking
 */
export const usePresence = () => {
  const { onlineUsers, subscribe, isConnected } = useWebSocket();
  const [presenceMap, setPresenceMap] = useState({});

  useEffect(() => {
    if (!isConnected) return;

    const unsubscribe = subscribe('presence', (data) => {
      setPresenceMap(prev => ({
        ...prev,
        [data.user_id]: {
          status: data.status || (data.event === 'user_connected' ? 'online' : 'offline'),
          lastSeen: new Date().toISOString()
        }
      }));
    });

    return unsubscribe;
  }, [subscribe, isConnected]);

  const isUserOnline = useCallback((userId) => {
    return onlineUsers.some(u => u.user_id === userId) || presenceMap[userId]?.status === 'online';
  }, [onlineUsers, presenceMap]);

  return {
    onlineUsers,
    presenceMap,
    isUserOnline,
    isConnected
  };
};

/**
 * Hook for dashboard auto-refresh
 */
export const useDashboardSync = (refreshFunction) => {
  const { subscribe, isConnected } = useWebSocket();
  const [lastRefresh, setLastRefresh] = useState(null);

  useEffect(() => {
    if (!isConnected) return;

    // Listen for dashboard refresh events
    const unsubscribe = subscribe('data_update:dashboard', (data) => {
      console.log('[Realtime] Dashboard refresh triggered');
      setLastRefresh(new Date().toISOString());
      
      if (refreshFunction) {
        refreshFunction();
      }
    });

    return unsubscribe;
  }, [subscribe, isConnected, refreshFunction]);

  // Also refresh on any important entity updates
  useEffect(() => {
    if (!isConnected) return;

    const entityTypes = ['task', 'release', 'alert', 'approval'];
    const unsubscribers = entityTypes.map(type =>
      subscribe(`data_update:${type}`, () => {
        // Debounce dashboard refresh
        setLastRefresh(new Date().toISOString());
        if (refreshFunction) {
          setTimeout(refreshFunction, 500);
        }
      })
    );

    return () => {
      unsubscribers.forEach(unsub => unsub && unsub());
    };
  }, [subscribe, isConnected, refreshFunction]);

  return { lastRefresh, isConnected };
};

export default {
  useRealtimeSync,
  useRealtimeSyncMultiple,
  useRealtimeNotifications,
  usePresence,
  useDashboardSync
};
