/**
 * LabelOS Communication Feed Page — Refactored with UI Kit
 * TICKET 2: Apple-level UX, WCAG AA compliant
 */
import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { 
  MessageSquare, Plus, Search, Bell, ChevronRight, 
  AlertCircle, Loader2, Heart, MessageCircle, Share2,
  User, Clock, MoreHorizontal, Send, AtSign, Hash
} from 'lucide-react';
import { useAuth } from '@/components/Auth';
import axios from 'axios';
import './CommFeed.css';

const API = process.env.REACT_APP_BACKEND_URL;

// ============== POST CARD ==============
const PostCard = ({ post, onComment, onLike }) => {
  const [liked, setLiked] = useState(post.liked || false);
  const [likeCount, setLikeCount] = useState(post.likes || 0);

  const handleLike = () => {
    setLiked(!liked);
    setLikeCount(prev => liked ? prev - 1 : prev + 1);
    onLike?.(post.id, !liked);
  };

  return (
    <article className="los-post" data-testid={`post-${post.id}`}>
      <div className="los-post__header">
        <div className="los-post__avatar">
          <span>{post.author_name?.charAt(0) || 'U'}</span>
        </div>
        <div className="los-post__author">
          <span className="los-post__author-name">{post.author_name || 'Utilisateur'}</span>
          <span className="los-post__time">
            <Clock size={12} />
            {post.created_at ? new Date(post.created_at).toLocaleDateString('fr-FR') : 'Récemment'}
          </span>
        </div>
        <button className="los-post__menu" aria-label="Plus d'options">
          <MoreHorizontal size={16} />
        </button>
      </div>
      
      <div className="los-post__content">
        <p>{post.content}</p>
        {post.mentions?.length > 0 && (
          <div className="los-post__mentions">
            {post.mentions.map((mention, i) => (
              <span key={i} className="los-post__mention">
                <AtSign size={12} />
                {mention}
              </span>
            ))}
          </div>
        )}
        {post.tags?.length > 0 && (
          <div className="los-post__tags">
            {post.tags.map((tag, i) => (
              <span key={i} className="los-post__tag">
                <Hash size={10} />
                {tag}
              </span>
            ))}
          </div>
        )}
      </div>
      
      <div className="los-post__actions">
        <button 
          className={`los-post__action ${liked ? 'los-post__action--liked' : ''}`}
          onClick={handleLike}
          aria-label={liked ? 'Ne plus aimer' : 'Aimer'}
        >
          <Heart size={16} fill={liked ? 'currentColor' : 'none'} />
          <span>{likeCount}</span>
        </button>
        <button 
          className="los-post__action"
          onClick={() => onComment?.(post)}
          aria-label="Commenter"
        >
          <MessageCircle size={16} />
          <span>{post.comments || 0}</span>
        </button>
        <button className="los-post__action" aria-label="Partager">
          <Share2 size={16} />
        </button>
      </div>
    </article>
  );
};

// ============== COMPOSE BOX ==============
const ComposeBox = ({ onSubmit }) => {
  const [content, setContent] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!content.trim()) return;
    
    setSubmitting(true);
    try {
      await onSubmit?.(content);
      setContent('');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <form className="los-compose" onSubmit={handleSubmit} data-testid="compose-box">
      <div className="los-compose__avatar">
        <User size={20} />
      </div>
      <div className="los-compose__input-wrapper">
        <textarea
          className="los-compose__input"
          placeholder="Partagez une mise à jour avec votre équipe..."
          value={content}
          onChange={(e) => setContent(e.target.value)}
          rows={3}
          maxLength={1000}
        />
        <div className="los-compose__footer">
          <span className="los-compose__count">{content.length}/1000</span>
          <button 
            type="submit" 
            className="los-compose__submit"
            disabled={!content.trim() || submitting}
          >
            {submitting ? (
              <Loader2 size={16} className="los-compose__spinner" />
            ) : (
              <Send size={16} />
            )}
            Publier
          </button>
        </div>
      </div>
    </form>
  );
};

// ============== EMPTY STATE ==============
const EmptyState = () => (
  <div className="los-empty-state" data-testid="feed-empty">
    <div className="los-empty-state__icon">
      <MessageSquare size={48} />
    </div>
    <h3 className="los-empty-state__title">Aucune publication</h3>
    <p className="los-empty-state__text">
      Soyez le premier à partager une mise à jour avec votre équipe.
    </p>
  </div>
);

// ============== MAIN COMPONENT ==============
export const CommFeed = () => {
  const navigate = useNavigate();
  const { token, user } = useAuth();
  const [posts, setPosts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [filter, setFilter] = useState('all');

  const fetchPosts = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const headers = token ? { Authorization: `Bearer ${token}` } : {};
      const res = await axios.get(`${API}/api/communication/posts`, { headers }).catch(() => ({ data: [] }));
      setPosts(res.data || []);
    } catch (err) {
      setError('Erreur lors du chargement du fil');
      console.error('Failed to fetch posts:', err);
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    fetchPosts();
  }, [fetchPosts]);

  const handleCreatePost = async (content) => {
    try {
      const headers = { 
        Authorization: `Bearer ${token}`,
        'Content-Type': 'application/json'
      };
      const res = await axios.post(`${API}/api/communication/posts`, { content }, { headers });
      setPosts(prev => [res.data, ...prev]);
    } catch (err) {
      setError('Erreur lors de la publication');
    }
  };

  const handleLike = async (postId, liked) => {
    try {
      const headers = { Authorization: `Bearer ${token}` };
      await axios.post(`${API}/api/communication/posts/${postId}/like`, { liked }, { headers });
    } catch (err) {
      // Silently handle like errors
    }
  };

  // Loading State
  if (loading) {
    return (
      <div className="los-comm los-comm--loading" data-testid="comm-loading">
        <div className="los-comm__loader">
          <Loader2 className="los-comm__spinner" />
          <span>Chargement du fil...</span>
        </div>
      </div>
    );
  }

  return (
    <div className="los-comm" data-testid="comm-feed">
      {/* Page Header */}
      <div className="los-comm__header">
        <div className="los-comm__title-group">
          <h1 className="los-comm__title">Communication</h1>
          <p className="los-comm__subtitle">Fil d'actualités et discussions internes</p>
        </div>
        <div className="los-comm__actions">
          <button 
            className="los-comm__action-btn los-comm__action-btn--secondary"
            onClick={() => navigate('/notifications')}
          >
            <Bell size={16} />
            Notifications
          </button>
        </div>
      </div>

      {/* Error Alert */}
      {error && (
        <div className="los-comm__alert" role="alert" data-testid="comm-error">
          <AlertCircle size={16} />
          <span>{error}</span>
          <button onClick={() => setError(null)} aria-label="Fermer">×</button>
        </div>
      )}

      {/* Main Content */}
      <div className="los-comm__main">
        {/* Compose Box */}
        <ComposeBox onSubmit={handleCreatePost} />

        {/* Filters */}
        <div className="los-comm__filters">
          <button 
            className={`los-comm__filter ${filter === 'all' ? 'los-comm__filter--active' : ''}`}
            onClick={() => setFilter('all')}
          >
            Tous
          </button>
          <button 
            className={`los-comm__filter ${filter === 'mentions' ? 'los-comm__filter--active' : ''}`}
            onClick={() => setFilter('mentions')}
          >
            <AtSign size={14} />
            Mentions
          </button>
          <button 
            className={`los-comm__filter ${filter === 'notes' ? 'los-comm__filter--active' : ''}`}
            onClick={() => setFilter('notes')}
          >
            Notes
          </button>
        </div>

        {/* Feed */}
        {posts.length > 0 ? (
          <div className="los-comm__feed">
            {posts.map(post => (
              <PostCard 
                key={post.id} 
                post={post} 
                onLike={handleLike}
                onComment={() => {}}
              />
            ))}
          </div>
        ) : (
          <EmptyState />
        )}
      </div>

      {/* Sidebar */}
      <aside className="los-comm__sidebar">
        <div className="los-comm__sidebar-section">
          <h3>Activité récente</h3>
          <div className="los-comm__activity-empty">
            <Clock size={20} />
            <span>Aucune activité récente</span>
          </div>
        </div>
        <div className="los-comm__sidebar-section">
          <h3>Membres actifs</h3>
          <div className="los-comm__members-empty">
            <User size={20} />
            <span>Aucun membre en ligne</span>
          </div>
        </div>
      </aside>
    </div>
  );
};

export default CommFeed;
