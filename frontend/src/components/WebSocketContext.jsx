// LabelOS WebSocket Context & Hook
// Real-time synchronization across the application

import React, { createContext, useContext, useEffect, useState, useCallback, useRef } from 'react';
import { useAuth } from './Auth';

const API_URL = process.env.REACT_APP_BACKEND_URL;

// Convert HTTP URL to WebSocket URL
const getWebSocketUrl = () => {
  const url = new URL(API_URL);
  const protocol = url.protocol === 'https:' ? 'wss:' : 'ws:';
  return `${protocol}//${url.host}/ws`;
};

// WebSocket Context
const WebSocketContext = createContext(null);

// Connection states
const ConnectionState = {
  CONNECTING: 'connecting',
  CONNECTED: 'connected',
  DISCONNECTED: 'disconnected',
  RECONNECTING: 'reconnecting',
  ERROR: 'error'
};

export const WebSocketProvider = ({ children }) => {
  const { token, user } = useAuth();
  const [connectionState, setConnectionState] = useState(ConnectionState.DISCONNECTED);
  const [onlineUsers, setOnlineUsers] = useState([]);
  const [lastMessage, setLastMessage] = useState(null);
  
  const wsRef = useRef(null);
  const reconnectTimeoutRef = useRef(null);
  const reconnectAttempts = useRef(0);
  const maxReconnectAttempts = 5;
  const eventListeners = useRef(new Map());
  const pingIntervalRef = useRef(null);

  // Subscribe to specific event types
  const subscribe = useCallback((eventType, callback) => {
    if (!eventListeners.current.has(eventType)) {
      eventListeners.current.set(eventType, new Set());
    }
    eventListeners.current.get(eventType).add(callback);
    
    // Return unsubscribe function
    return () => {
      const listeners = eventListeners.current.get(eventType);
      if (listeners) {
        listeners.delete(callback);
      }
    };
  }, []);

  // Emit event to all listeners
  const emitEvent = useCallback((eventType, data) => {
    const listeners = eventListeners.current.get(eventType);
    if (listeners) {
      listeners.forEach(callback => {
        try {
          callback(data);
        } catch (err) {
          console.error('WebSocket listener error:', err);
        }
      });
    }
  }, []);

  // Send message through WebSocket
  const sendMessage = useCallback((type, channel, payload) => {
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type, channel, payload }));
      return true;
    }
    return false;
  }, []);

  // Subscribe to a channel
  const subscribeToChannel = useCallback((channel) => {
    return sendMessage('subscribe', channel, {});
  }, [sendMessage]);

  // Unsubscribe from a channel
  const unsubscribeFromChannel = useCallback((channel) => {
    return sendMessage('unsubscribe', channel, {});
  }, [sendMessage]);

  // Broadcast to workspace
  const broadcastToWorkspace = useCallback((eventType, data) => {
    return sendMessage('broadcast', '', { event_type: eventType, ...data });
  }, [sendMessage]);

  // Connect to WebSocket
  const connect = useCallback(() => {
    if (!token) return;
    
    // Don't reconnect if already connected
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      return;
    }

    setConnectionState(ConnectionState.CONNECTING);
    
    const workspaceId = user?.primary_workspace_id || '';
    const wsUrl = `${getWebSocketUrl()}?token=${token}&workspace_id=${workspaceId}`;
    
    try {
      const ws = new WebSocket(wsUrl);
      wsRef.current = ws;

      ws.onopen = () => {
        console.log('WebSocket connected');
        setConnectionState(ConnectionState.CONNECTED);
        reconnectAttempts.current = 0;
        
        // Start ping interval to keep connection alive
        pingIntervalRef.current = setInterval(() => {
          sendMessage('ping', '', {});
        }, 30000);
      };

      ws.onmessage = (event) => {
        try {
          const message = JSON.parse(event.data);
          setLastMessage(message);
          
          // Handle different message types
          switch (message.type) {
            case 'connected':
              setOnlineUsers(message.payload?.online_users || []);
              emitEvent('connected', message.payload);
              break;
              
            case 'presence':
              if (message.payload?.event === 'user_connected') {
                setOnlineUsers(prev => [...prev, { user_id: message.payload.user_id }]);
              } else if (message.payload?.event === 'user_disconnected') {
                setOnlineUsers(prev => prev.filter(u => u.user_id !== message.payload.user_id));
              }
              emitEvent('presence', message.payload);
              break;
              
            case 'data_update':
              emitEvent('data_update', message.payload);
              emitEvent(`data_update:${message.payload.entity_type}`, message.payload);
              break;
              
            case 'notification':
              emitEvent('notification', message.payload);
              break;
              
            case 'online_users':
              setOnlineUsers(message.payload?.users || []);
              break;
              
            case 'pong':
              // Keep-alive response
              break;
              
            default:
              emitEvent(message.type, message.payload);
          }
        } catch (err) {
          console.error('WebSocket message parse error:', err);
        }
      };

      ws.onerror = (error) => {
        console.error('WebSocket error:', error);
        setConnectionState(ConnectionState.ERROR);
      };

      ws.onclose = (event) => {
        console.log('WebSocket closed:', event.code, event.reason);
        setConnectionState(ConnectionState.DISCONNECTED);
        
        // Clear ping interval
        if (pingIntervalRef.current) {
          clearInterval(pingIntervalRef.current);
        }
        
        // Attempt reconnection
        if (reconnectAttempts.current < maxReconnectAttempts) {
          setConnectionState(ConnectionState.RECONNECTING);
          const delay = Math.min(1000 * Math.pow(2, reconnectAttempts.current), 30000);
          reconnectTimeoutRef.current = setTimeout(() => {
            reconnectAttempts.current++;
            connect();
          }, delay);
        }
      };
    } catch (err) {
      console.error('WebSocket connection error:', err);
      setConnectionState(ConnectionState.ERROR);
    }
  }, [token, user, sendMessage, emitEvent]);

  // Disconnect
  const disconnect = useCallback(() => {
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
    }
    if (pingIntervalRef.current) {
      clearInterval(pingIntervalRef.current);
    }
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
    setConnectionState(ConnectionState.DISCONNECTED);
  }, []);

  // Connect when token is available
  useEffect(() => {
    if (token) {
      connect();
    }
    return () => {
      disconnect();
    };
  }, [token, connect, disconnect]);

  const value = {
    // State
    connectionState,
    isConnected: connectionState === ConnectionState.CONNECTED,
    onlineUsers,
    lastMessage,
    
    // Methods
    subscribe,
    subscribeToChannel,
    unsubscribeFromChannel,
    sendMessage,
    broadcastToWorkspace,
    connect,
    disconnect,
    
    // Constants
    ConnectionState
  };

  return (
    <WebSocketContext.Provider value={value}>
      {children}
    </WebSocketContext.Provider>
  );
};

// Hook to use WebSocket
export const useWebSocket = () => {
  const context = useContext(WebSocketContext);
  if (!context) {
    throw new Error('useWebSocket must be used within a WebSocketProvider');
  }
  return context;
};

// Hook for data updates with auto-refresh
export const useRealtimeData = (entityType, fetchFunction, dependencies = []) => {
  const { subscribe, isConnected } = useWebSocket();
  const [refreshTrigger, setRefreshTrigger] = useState(0);

  useEffect(() => {
    if (!isConnected) return;

    const unsubscribe = subscribe(`data_update:${entityType}`, (data) => {
      console.log(`Real-time update for ${entityType}:`, data);
      setRefreshTrigger(prev => prev + 1);
    });

    return unsubscribe;
  }, [entityType, subscribe, isConnected]);

  useEffect(() => {
    if (fetchFunction) {
      fetchFunction();
    }
  }, [refreshTrigger, ...dependencies]);

  return { refreshTrigger, isConnected };
};

// Hook for online presence
export const useOnlinePresence = () => {
  const { onlineUsers, isConnected, subscribe } = useWebSocket();
  const [presence, setPresence] = useState({});

  useEffect(() => {
    if (!isConnected) return;

    const unsubscribe = subscribe('presence', (data) => {
      setPresence(prev => ({
        ...prev,
        [data.user_id]: data.status
      }));
    });

    return unsubscribe;
  }, [subscribe, isConnected]);

  const isUserOnline = useCallback((userId) => {
    return onlineUsers.some(u => u.user_id === userId);
  }, [onlineUsers]);

  return { onlineUsers, presence, isUserOnline, isConnected };
};

export default WebSocketContext;
