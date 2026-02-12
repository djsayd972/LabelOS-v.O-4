/**
 * LabelOS Artists Page — Refactored with UI Kit
 * TICKET 2: Apple-level UX, WCAG AA compliant
 */
import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { 
  Music, Plus, Search, Filter, ChevronRight, 
  MoreVertical, Edit, Trash2, Eye, AlertCircle,
  Loader2, Users, Globe, Mail
} from 'lucide-react';
import { useAuth } from '@/components/Auth';
import axios from 'axios';
import './ArtistsPage.css';

const API = process.env.REACT_APP_BACKEND_URL;

// ============== ARTIST ROW ==============
const ArtistRow = ({ artist, onView, onEdit, onDelete }) => {
  const [menuOpen, setMenuOpen] = useState(false);

  return (
    <div className="los-artist-row" data-testid={`artist-row-${artist.id}`}>
      <button 
        className="los-artist-row__main" 
        onClick={() => onView(artist.id)}
        aria-label={`Voir ${artist.stage_name}`}
      >
        <div className="los-artist-row__avatar">
          <span>{artist.stage_name?.charAt(0) || 'A'}</span>
        </div>
        <div className="los-artist-row__info">
          <span className="los-artist-row__name">{artist.stage_name || 'Sans nom'}</span>
          <span className="los-artist-row__meta">
            {artist.main_genre && <span className="los-artist-row__genre">{artist.main_genre}</span>}
            {artist.country && (
              <>
                <span className="los-artist-row__separator">•</span>
                <Globe size={12} />
                <span>{artist.country}</span>
              </>
            )}
          </span>
        </div>
        <div className={`los-artist-row__status los-artist-row__status--${artist.status || 'active'}`}>
          {artist.status || 'active'}
        </div>
      </button>
      
      <div className="los-artist-row__actions">
        <button 
          className="los-artist-row__action-btn"
          onClick={() => setMenuOpen(!menuOpen)}
          aria-label="Actions"
          aria-expanded={menuOpen}
        >
          <MoreVertical size={16} />
        </button>
        
        {menuOpen && (
          <>
            <div className="los-artist-row__overlay" onClick={() => setMenuOpen(false)} />
            <div className="los-artist-row__menu" role="menu">
              <button onClick={() => { onView(artist.id); setMenuOpen(false); }} role="menuitem">
                <Eye size={14} />
                <span>Voir détails</span>
              </button>
              <button onClick={() => { onEdit(artist.id); setMenuOpen(false); }} role="menuitem">
                <Edit size={14} />
                <span>Modifier</span>
              </button>
              <button 
                onClick={() => { onDelete(artist); setMenuOpen(false); }} 
                role="menuitem"
                className="los-artist-row__menu-danger"
              >
                <Trash2 size={14} />
                <span>Supprimer</span>
              </button>
            </div>
          </>
        )}
      </div>
    </div>
  );
};

// ============== CONFIRM DIALOG ==============
const ConfirmDialog = ({ title, message, onConfirm, onCancel, loading }) => (
  <div className="los-dialog-overlay" onClick={onCancel}>
    <div className="los-dialog" onClick={e => e.stopPropagation()} role="alertdialog">
      <h3 className="los-dialog__title">{title}</h3>
      <p className="los-dialog__message">{message}</p>
      <div className="los-dialog__actions">
        <button 
          className="los-dialog__btn los-dialog__btn--secondary"
          onClick={onCancel}
          disabled={loading}
        >
          Annuler
        </button>
        <button 
          className="los-dialog__btn los-dialog__btn--danger"
          onClick={onConfirm}
          disabled={loading}
        >
          {loading ? <Loader2 size={16} className="los-dialog__spinner" /> : null}
          Supprimer
        </button>
      </div>
    </div>
  </div>
);

// ============== EMPTY STATE ==============
const EmptyState = ({ onCreateClick }) => (
  <div className="los-empty-state" data-testid="artists-empty">
    <div className="los-empty-state__icon">
      <Music size={48} />
    </div>
    <h3 className="los-empty-state__title">Aucun artiste</h3>
    <p className="los-empty-state__text">
      Commencez à construire votre roster en ajoutant votre premier artiste.
    </p>
    <button className="los-empty-state__btn" onClick={onCreateClick}>
      <Plus size={18} />
      Créer un artiste
    </button>
  </div>
);

// ============== MAIN COMPONENT ==============
export const ArtistsPage = () => {
  const navigate = useNavigate();
  const { token } = useAuth();
  const [artists, setArtists] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleting, setDeleting] = useState(false);

  const fetchArtists = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const headers = token ? { Authorization: `Bearer ${token}` } : {};
      const res = await axios.get(`${API}/api/artists`, { headers });
      setArtists(res.data || []);
    } catch (err) {
      setError('Erreur lors du chargement des artistes');
      console.error('Failed to fetch artists:', err);
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    fetchArtists();
  }, [fetchArtists]);

  const handleDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      const headers = token ? { Authorization: `Bearer ${token}` } : {};
      await axios.delete(`${API}/api/artists/${deleteTarget.id}`, { headers });
      setArtists(prev => prev.filter(a => a.id !== deleteTarget.id));
      setDeleteTarget(null);
    } catch (err) {
      setError('Erreur lors de la suppression');
    } finally {
      setDeleting(false);
    }
  };

  // Filter artists
  const filteredArtists = artists.filter(artist => {
    const matchesSearch = !searchQuery || 
      artist.stage_name?.toLowerCase().includes(searchQuery.toLowerCase()) ||
      artist.main_genre?.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesStatus = statusFilter === 'all' || artist.status === statusFilter;
    return matchesSearch && matchesStatus;
  });

  // Loading State
  if (loading) {
    return (
      <div className="los-artists los-artists--loading" data-testid="artists-loading">
        <div className="los-artists__loader">
          <Loader2 className="los-artists__spinner" />
          <span>Chargement des artistes...</span>
        </div>
      </div>
    );
  }

  return (
    <div className="los-artists" data-testid="artists-page">
      {/* Page Header */}
      <div className="los-artists__header">
        <div className="los-artists__title-group">
          <h1 className="los-artists__title">Artistes</h1>
          <p className="los-artists__subtitle">{artists.length} artiste{artists.length !== 1 ? 's' : ''} dans votre roster</p>
        </div>
        <button 
          className="los-artists__create-btn"
          onClick={() => navigate('/artists/new')}
          data-testid="create-artist-btn"
        >
          <Plus size={18} />
          Nouvel artiste
        </button>
      </div>

      {/* Error Alert */}
      {error && (
        <div className="los-artists__alert" role="alert" data-testid="artists-error">
          <AlertCircle size={16} />
          <span>{error}</span>
          <button onClick={() => setError(null)} aria-label="Fermer">×</button>
        </div>
      )}

      {/* Filters */}
      <div className="los-artists__filters">
        <div className="los-artists__search">
          <Search size={16} className="los-artists__search-icon" />
          <input
            type="text"
            placeholder="Rechercher un artiste..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="los-artists__search-input"
            data-testid="artists-search"
          />
        </div>
        <div className="los-artists__filter">
          <Filter size={14} />
          <select 
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="los-artists__filter-select"
            data-testid="artists-filter"
          >
            <option value="all">Tous les statuts</option>
            <option value="active">Actifs</option>
            <option value="inactive">Inactifs</option>
          </select>
        </div>
      </div>

      {/* Content */}
      {filteredArtists.length > 0 ? (
        <div className="los-artists__list">
          {filteredArtists.map(artist => (
            <ArtistRow
              key={artist.id}
              artist={artist}
              onView={(id) => navigate(`/artists/${id}`)}
              onEdit={(id) => navigate(`/artists/${id}/edit`)}
              onDelete={(a) => setDeleteTarget(a)}
            />
          ))}
        </div>
      ) : artists.length === 0 ? (
        <EmptyState onCreateClick={() => navigate('/artists/new')} />
      ) : (
        <div className="los-artists__no-results">
          <Search size={24} />
          <p>Aucun résultat pour "{searchQuery}"</p>
        </div>
      )}

      {/* Delete Confirmation Dialog */}
      {deleteTarget && (
        <ConfirmDialog
          title="Supprimer l'artiste"
          message={`Êtes-vous sûr de vouloir supprimer ${deleteTarget.stage_name} ? Cette action est irréversible.`}
          onConfirm={handleDelete}
          onCancel={() => setDeleteTarget(null)}
          loading={deleting}
        />
      )}
    </div>
  );
};

export default ArtistsPage;
