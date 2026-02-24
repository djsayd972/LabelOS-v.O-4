/* LabelOS - AI Chat Assistant Component
 * Conversational AI interface for workspace operations
 * Can be used in cockpits or as a global floating chat
 */

import { useState, useEffect, useRef, useCallback } from 'react';
import { useAuth } from '../Auth';
import { 
  MessageCircle, Send, X, Minimize2, Maximize2, 
  Bot, User, Loader2, Trash2, Plus, History,
  Sparkles, ChevronDown
} from 'lucide-react';
import './AIChatAssistant.css';

const API = process.env.REACT_APP_BACKEND_URL;

// Message bubble component
const MessageBubble = ({ message, isUser }) => (
  <div className={`message-bubble ${isUser ? 'user' : 'assistant'}`}>
    <div className="message-avatar">
      {isUser ? <User size={16} /> : <Bot size={16} />}
    </div>
    <div className="message-content">
      <p>{message.content}</p>
      <span className="message-time">
        {new Date(message.timestamp).toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' })}
      </span>
    </div>
  </div>
);

// Conversation list item
const ConversationItem = ({ conversation, isActive, onClick, onDelete }) => (
  <div 
    className={`conversation-item ${isActive ? 'active' : ''}`}
    onClick={onClick}
  >
    <div className="conv-info">
      <span className="conv-title">{conversation.title}</span>
      <span className="conv-preview">{conversation.last_message}</span>
    </div>
    <button 
      className="conv-delete" 
      onClick={(e) => { e.stopPropagation(); onDelete(conversation.id); }}
      title="Supprimer"
    >
      <Trash2 size={14} />
    </button>
  </div>
);

// Main AI Chat component
export const AIChatAssistant = ({ 
  embedded = false,  // true = embedded in cockpit, false = floating
  defaultOpen = false 
}) => {
  const { token } = useAuth();
  const [isOpen, setIsOpen] = useState(defaultOpen || embedded);
  const [isMinimized, setIsMinimized] = useState(false);
  const [showHistory, setShowHistory] = useState(false);
  const [conversations, setConversations] = useState([]);
  const [currentConversationId, setCurrentConversationId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [inputValue, setInputValue] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  
  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);

  // Scroll to bottom of messages
  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  // Fetch conversations
  const fetchConversations = useCallback(async () => {
    if (!token) return;
    
    try {
      const res = await fetch(`${API}/api/ai/conversations`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (res.ok) {
        const data = await res.json();
        setConversations(data);
      }
    } catch (err) {
      console.error('Failed to fetch conversations:', err);
    }
  }, [token]);

  // Fetch messages for a conversation
  const fetchMessages = useCallback(async (conversationId) => {
    if (!token || !conversationId) return;
    
    try {
      const res = await fetch(`${API}/api/ai/conversations/${conversationId}/messages`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (res.ok) {
        const data = await res.json();
        setMessages(data.messages || []);
      }
    } catch (err) {
      console.error('Failed to fetch messages:', err);
    }
  }, [token]);

  useEffect(() => {
    let isMounted = true;
    
    if (isOpen && token) {
      const load = async () => {
        try {
          const res = await fetch(`${API}/api/ai/conversations`, {
            headers: { 'Authorization': `Bearer ${token}` }
          });
          if (res.ok && isMounted) {
            const data = await res.json();
            setConversations(data);
          }
        } catch (err) {
          if (isMounted) console.error('Failed to fetch conversations:', err);
        }
      };
      load();
    }
    
    return () => {
      isMounted = false;
    };
  }, [isOpen, token]);

  useEffect(() => {
    let isMounted = true;
    
    if (currentConversationId && token) {
      const load = async () => {
        try {
          const res = await fetch(`${API}/api/ai/conversations/${currentConversationId}/messages`, {
            headers: { 'Authorization': `Bearer ${token}` }
          });
          if (res.ok && isMounted) {
            const data = await res.json();
            setMessages(data.messages || []);
          }
        } catch (err) {
          if (isMounted) console.error('Failed to fetch messages:', err);
        }
      };
      load();
    }
    
    return () => {
      isMounted = false;
    };
  }, [currentConversationId, token]);

  // Send message
  const sendMessage = async () => {
    if (!inputValue.trim() || isLoading || !token) return;
    
    const userMessage = inputValue.trim();
    setInputValue('');
    setError(null);
    
    // Add user message to UI immediately
    const tempUserMsg = {
      role: 'user',
      content: userMessage,
      timestamp: new Date().toISOString()
    };
    setMessages(prev => [...prev, tempUserMsg]);
    
    setIsLoading(true);
    
    try {
      const res = await fetch(`${API}/api/ai/chat`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          message: userMessage,
          conversation_id: currentConversationId
        })
      });
      
      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.detail || 'Erreur de communication');
      }
      
      const data = await res.json();
      
      // Set conversation ID if new
      if (!currentConversationId) {
        setCurrentConversationId(data.conversation_id);
      }
      
      // Add assistant response
      const assistantMsg = {
        role: 'assistant',
        content: data.response,
        timestamp: data.timestamp
      };
      setMessages(prev => [...prev, assistantMsg]);
      
      // Refresh conversations list
      fetchConversations();
      
    } catch (err) {
      console.error('Chat error:', err);
      setError(err.message);
      // Remove the temp user message on error
      setMessages(prev => prev.slice(0, -1));
    } finally {
      setIsLoading(false);
    }
  };

  // Handle key press
  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  // Start new conversation
  const startNewConversation = () => {
    setCurrentConversationId(null);
    setMessages([]);
    setShowHistory(false);
    inputRef.current?.focus();
  };

  // Delete conversation
  const deleteConversation = async (convId) => {
    if (!token) return;
    
    try {
      await fetch(`${API}/api/ai/conversations/${convId}`, {
        method: 'DELETE',
        headers: { 'Authorization': `Bearer ${token}` }
      });
      
      if (convId === currentConversationId) {
        startNewConversation();
      }
      
      fetchConversations();
    } catch (err) {
      console.error('Delete error:', err);
    }
  };

  // Select conversation
  const selectConversation = (conv) => {
    setCurrentConversationId(conv.id);
    setShowHistory(false);
  };

  // Floating chat button (when not embedded)
  if (!embedded && !isOpen) {
    return (
      <button 
        className="ai-chat-fab"
        onClick={() => setIsOpen(true)}
        data-testid="ai-chat-fab"
      >
        <Sparkles size={24} />
        <span>Assistant IA</span>
      </button>
    );
  }

  // Minimized state
  if (!embedded && isMinimized) {
    return (
      <div className="ai-chat-minimized" onClick={() => setIsMinimized(false)}>
        <Bot size={20} />
        <span>Assistant IA</span>
        <button onClick={(e) => { e.stopPropagation(); setIsOpen(false); setIsMinimized(false); }}>
          <X size={16} />
        </button>
      </div>
    );
  }

  return (
    <div className={`ai-chat-container ${embedded ? 'embedded' : 'floating'}`} data-testid="ai-chat-container">
      {/* Header */}
      <div className="ai-chat-header">
        <div className="header-left">
          <Bot size={20} />
          <span>Assistant IA</span>
          <span className="powered-by">Claude</span>
        </div>
        <div className="header-actions">
          <button onClick={() => setShowHistory(!showHistory)} title="Historique">
            <History size={18} />
          </button>
          <button onClick={startNewConversation} title="Nouvelle conversation">
            <Plus size={18} />
          </button>
          {!embedded && (
            <>
              <button onClick={() => setIsMinimized(true)} title="Minimiser">
                <Minimize2 size={18} />
              </button>
              <button onClick={() => setIsOpen(false)} title="Fermer">
                <X size={18} />
              </button>
            </>
          )}
        </div>
      </div>

      {/* History sidebar */}
      {showHistory && (
        <div className="ai-chat-history">
          <h4>Conversations</h4>
          {conversations.length === 0 ? (
            <p className="no-history">Aucune conversation</p>
          ) : (
            <div className="conversations-list">
              {conversations.map(conv => (
                <ConversationItem
                  key={conv.id}
                  conversation={conv}
                  isActive={conv.id === currentConversationId}
                  onClick={() => selectConversation(conv)}
                  onDelete={deleteConversation}
                />
              ))}
            </div>
          )}
        </div>
      )}

      {/* Messages area */}
      <div className="ai-chat-messages">
        {messages.length === 0 ? (
          <div className="chat-welcome">
            <Sparkles size={32} />
            <h3>Bonjour ! Je suis votre assistant.</h3>
            <p>Posez-moi des questions sur vos tâches, releases, équipe...</p>
            <div className="suggested-prompts">
              <button onClick={() => setInputValue("Quelles sont mes tâches en retard ?")}>
                Mes tâches en retard
              </button>
              <button onClick={() => setInputValue("Résumé de l'état du workspace")}>
                État du workspace
              </button>
              <button onClick={() => setInputValue("Quelles releases sont prêtes ?")}>
                Releases prêtes
              </button>
            </div>
          </div>
        ) : (
          <>
            {messages.map((msg, idx) => (
              <MessageBubble 
                key={idx} 
                message={msg} 
                isUser={msg.role === 'user'} 
              />
            ))}
            {isLoading && (
              <div className="message-bubble assistant loading">
                <div className="message-avatar"><Bot size={16} /></div>
                <div className="message-content">
                  <Loader2 size={18} className="spin" />
                  <span>Réflexion en cours...</span>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </>
        )}
      </div>

      {/* Error display */}
      {error && (
        <div className="ai-chat-error">
          <span>{error}</span>
          <button onClick={() => setError(null)}>×</button>
        </div>
      )}

      {/* Input area */}
      <div className="ai-chat-input">
        <textarea
          ref={inputRef}
          value={inputValue}
          onChange={(e) => setInputValue(e.target.value)}
          onKeyPress={handleKeyPress}
          placeholder="Posez votre question..."
          rows={1}
          disabled={isLoading}
        />
        <button 
          onClick={sendMessage} 
          disabled={!inputValue.trim() || isLoading}
          className="send-btn"
        >
          {isLoading ? <Loader2 size={18} className="spin" /> : <Send size={18} />}
        </button>
      </div>
    </div>
  );
};

// Global floating chat wrapper (for App.js)
// Uses stable mounting to prevent "removeChild" errors during auth transitions
export const GlobalAIChat = () => {
  const { isAuthenticated, token } = useAuth();
  const [shouldRender, setShouldRender] = useState(false);
  const mountedRef = useRef(true);
  
  // Delay rendering to avoid hydration issues and DOM conflicts
  useEffect(() => {
    mountedRef.current = true;
    
    if (isAuthenticated && token) {
      // Use requestAnimationFrame for more stable mounting
      const frame = requestAnimationFrame(() => {
        if (mountedRef.current) {
          setShouldRender(true);
        }
      });
      return () => {
        cancelAnimationFrame(frame);
        mountedRef.current = false;
      };
    } else {
      setShouldRender(false);
    }
    
    return () => {
      mountedRef.current = false;
    };
  }, [isAuthenticated, token]);
  
  // Only show for authenticated users - render nothing instead of null
  // to avoid DOM node removal issues
  if (!shouldRender) {
    return <div data-testid="ai-chat-placeholder" style={{ display: 'none' }} />;
  }
  
  return <AIChatAssistant embedded={false} defaultOpen={false} />;
};

export default AIChatAssistant;
