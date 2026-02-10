// LabelOS V3 - Comments Thread Component
// Contextual comments for any entity
// NON-DESTRUCTIVE: New component

import { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../Auth';
import { 
  MessageSquare, Send, Reply, MoreVertical, Edit2, 
  Trash2, X, User, Clock
} from 'lucide-react';
import './CommentsThread.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

// Single comment component
const Comment = ({ comment, onReply, onEdit, onDelete, currentUserId, showReplies = true }) => {
  const [showReplyForm, setShowReplyForm] = useState(false);
  const [showMenu, setShowMenu] = useState(false);
  const [replies, setReplies] = useState([]);
  const [loadingReplies, setLoadingReplies] = useState(false);
  const { token } = useAuth();

  const isAuthor = comment.author_id === currentUserId;
  const timeAgo = formatTimeAgo(comment.created_at);

  const loadReplies = async () => {
    if (!comment.replies_count || replies.length > 0) return;
    
    setLoadingReplies(true);
    try {
      const res = await fetch(`${API_URL}/api/communication/comments/${comment.id}/replies`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (res.ok) {
        const data = await res.json();
        setReplies(data.replies || []);
      }
    } catch (err) {
      console.error('Failed to load replies:', err);
    } finally {
      setLoadingReplies(false);
    }
  };

  return (
    <div className="comment" data-testid={`comment-${comment.id}`}>
      <div className="comment-avatar">
        {comment.author_name?.charAt(0)?.toUpperCase() || '?'}
      </div>
      
      <div className="comment-body">
        <div className="comment-header">
          <span className="author-name">{comment.author_name}</span>
          <span className="comment-time">
            <Clock size={12} /> {timeAgo}
            {comment.is_edited && <span className="edited">(modifié)</span>}
          </span>
          
          {isAuthor && (
            <div className="comment-menu">
              <button onClick={() => setShowMenu(!showMenu)} className="menu-btn">
                <MoreVertical size={14} />
              </button>
              {showMenu && (
                <div className="menu-dropdown">
                  <button onClick={() => { onEdit(comment); setShowMenu(false); }}>
                    <Edit2 size={14} /> Modifier
                  </button>
                  <button onClick={() => { onDelete(comment.id); setShowMenu(false); }} className="danger">
                    <Trash2 size={14} /> Supprimer
                  </button>
                </div>
              )}
            </div>
          )}
        </div>

        <div className="comment-content">
          {comment.content}
        </div>

        <div className="comment-actions">
          <button onClick={() => setShowReplyForm(!showReplyForm)} className="action-btn">
            <Reply size={14} /> Répondre
          </button>
          {comment.replies_count > 0 && showReplies && (
            <button onClick={loadReplies} className="action-btn">
              {loadingReplies ? 'Chargement...' : `${comment.replies_count} réponse(s)`}
            </button>
          )}
        </div>

        {/* Reply Form */}
        {showReplyForm && (
          <div className="reply-form">
            <CommentInput 
              onSubmit={(content) => {
                onReply(comment.id, content);
                setShowReplyForm(false);
              }}
              placeholder="Écrire une réponse..."
              autoFocus
              compact
            />
          </div>
        )}

        {/* Replies */}
        {replies.length > 0 && (
          <div className="replies">
            {replies.map(reply => (
              <Comment 
                key={reply.id}
                comment={reply}
                onReply={onReply}
                onEdit={onEdit}
                onDelete={onDelete}
                currentUserId={currentUserId}
                showReplies={false}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

// Comment input component
const CommentInput = ({ onSubmit, placeholder = "Ajouter un commentaire...", autoFocus = false, compact = false }) => {
  const [content, setContent] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!content.trim() || submitting) return;
    
    setSubmitting(true);
    await onSubmit(content.trim());
    setContent('');
    setSubmitting(false);
  };

  return (
    <form onSubmit={handleSubmit} className={`comment-input ${compact ? 'compact' : ''}`}>
      <textarea
        value={content}
        onChange={(e) => setContent(e.target.value)}
        placeholder={placeholder}
        autoFocus={autoFocus}
        rows={compact ? 1 : 2}
        onKeyDown={(e) => {
          if (e.key === 'Enter' && (e.metaKey || e.ctrlKey)) {
            handleSubmit(e);
          }
        }}
      />
      <button type="submit" disabled={!content.trim() || submitting}>
        <Send size={16} />
      </button>
    </form>
  );
};

// Main comments thread component
export const CommentsThread = ({ entityType, entityId, title = "Commentaires" }) => {
  const { token, user } = useAuth();
  const [comments, setComments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [editingComment, setEditingComment] = useState(null);

  // Fetch comments
  const fetchComments = useCallback(async () => {
    if (!entityType || !entityId) return;
    
    setLoading(true);
    setError(null);

    try {
      const res = await fetch(
        `${API_URL}/api/communication/comments/${entityType}/${entityId}`,
        { headers: { 'Authorization': `Bearer ${token}` } }
      );

      if (!res.ok) throw new Error('Failed to load comments');

      const data = await res.json();
      setComments(data.comments || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [entityType, entityId, token]);

  useEffect(() => {
    fetchComments();
  }, [fetchComments]);

  // Add comment
  const handleAddComment = async (content, parentId = null) => {
    try {
      const res = await fetch(`${API_URL}/api/communication/comments`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          entity_type: entityType,
          entity_id: entityId,
          content,
          parent_id: parentId
        })
      });

      if (!res.ok) throw new Error('Failed to add comment');

      fetchComments();
    } catch (err) {
      console.error('Failed to add comment:', err);
    }
  };

  // Edit comment
  const handleEditComment = async (commentId, content) => {
    try {
      const res = await fetch(`${API_URL}/api/communication/comments/${commentId}`, {
        method: 'PUT',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ content })
      });

      if (!res.ok) throw new Error('Failed to edit comment');

      setEditingComment(null);
      fetchComments();
    } catch (err) {
      console.error('Failed to edit comment:', err);
    }
  };

  // Delete comment
  const handleDeleteComment = async (commentId) => {
    if (!window.confirm('Supprimer ce commentaire ?')) return;

    try {
      const res = await fetch(`${API_URL}/api/communication/comments/${commentId}`, {
        method: 'DELETE',
        headers: { 'Authorization': `Bearer ${token}` }
      });

      if (!res.ok) throw new Error('Failed to delete comment');

      fetchComments();
    } catch (err) {
      console.error('Failed to delete comment:', err);
    }
  };

  if (loading) {
    return (
      <div className="comments-thread loading">
        <div className="loading-text">Chargement des commentaires...</div>
      </div>
    );
  }

  return (
    <div className="comments-thread" data-testid="comments-thread">
      <div className="thread-header">
        <MessageSquare size={18} />
        <h3>{title}</h3>
        <span className="comment-count">{comments.length}</span>
      </div>

      {/* Comment Input */}
      <CommentInput onSubmit={(content) => handleAddComment(content)} />

      {/* Comments List */}
      <div className="comments-list">
        {comments.length === 0 ? (
          <div className="no-comments">
            <MessageSquare size={24} />
            <p>Aucun commentaire</p>
            <span>Soyez le premier à commenter</span>
          </div>
        ) : (
          comments.map(comment => (
            <Comment
              key={comment.id}
              comment={comment}
              onReply={(parentId, content) => handleAddComment(content, parentId)}
              onEdit={setEditingComment}
              onDelete={handleDeleteComment}
              currentUserId={user?.id}
            />
          ))
        )}
      </div>

      {/* Edit Modal */}
      {editingComment && (
        <div className="edit-modal-overlay" onClick={() => setEditingComment(null)}>
          <div className="edit-modal" onClick={e => e.stopPropagation()}>
            <div className="modal-header">
              <h4>Modifier le commentaire</h4>
              <button onClick={() => setEditingComment(null)}>
                <X size={18} />
              </button>
            </div>
            <EditCommentForm
              comment={editingComment}
              onSave={(content) => handleEditComment(editingComment.id, content)}
              onCancel={() => setEditingComment(null)}
            />
          </div>
        </div>
      )}
    </div>
  );
};

// Edit comment form
const EditCommentForm = ({ comment, onSave, onCancel }) => {
  const [content, setContent] = useState(comment.content);

  return (
    <div className="edit-form">
      <textarea
        value={content}
        onChange={(e) => setContent(e.target.value)}
        rows={3}
        autoFocus
      />
      <div className="edit-actions">
        <button onClick={onCancel} className="btn-cancel">Annuler</button>
        <button onClick={() => onSave(content)} className="btn-save" disabled={!content.trim()}>
          Enregistrer
        </button>
      </div>
    </div>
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

export default CommentsThread;
