/**
 * LabelOS Projects Page — Refactored with UI Kit
 * TICKET 2: Apple-level UX, WCAG AA compliant
 */
import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { 
  FolderKanban, Plus, Search, Filter, ChevronRight, 
  MoreVertical, Edit, Trash2, Eye, AlertCircle,
  Loader2, Calendar, Clock, CheckCircle
} from 'lucide-react';
import { useAuth } from '@/components/Auth';
import axios from 'axios';
import './ProjectsPage.css';

const API = process.env.REACT_APP_BACKEND_URL;

// Status configuration
const STATUS_CONFIG = {
  planning: { label: 'Planification', color: 'blue', icon: Calendar },
  production: { label: 'Production', color: 'yellow', icon: Clock },
  completed: { label: 'Terminé', color: 'green', icon: CheckCircle },
  on_hold: { label: 'En pause', color: 'gray', icon: Clock },
};

// ============== PROJECT ROW ==============
const ProjectRow = ({ project, onView, onEdit, onDelete }) => {
  const [menuOpen, setMenuOpen] = useState(false);
  const status = STATUS_CONFIG[project.status] || STATUS_CONFIG.planning;
  const StatusIcon = status.icon;

  return (
    <div className="los-project-row" data-testid={`project-row-${project.id}`}>
      <button 
        className="los-project-row__main" 
        onClick={() => onView(project.id)}
        aria-label={`Voir ${project.title}`}
      >
        <div className="los-project-row__icon">
          <FolderKanban size={20} />
        </div>
        <div className="los-project-row__info">
          <span className="los-project-row__title">{project.title || 'Sans titre'}</span>
          <span className="los-project-row__meta">
            {project.type && <span className="los-project-row__type">{project.type}</span>}
            {project.artist_name && (
              <>
                <span className="los-project-row__separator">•</span>
                <span>{project.artist_name}</span>
              </>
            )}
          </span>
        </div>
        <div className={`los-project-row__status los-project-row__status--${status.color}`}>
          <StatusIcon size={12} />
          {status.label}
        </div>
      </button>
      
      <div className="los-project-row__actions">
        <button 
          className="los-project-row__action-btn"
          onClick={() => setMenuOpen(!menuOpen)}
          aria-label="Actions"
          aria-expanded={menuOpen}
        >
          <MoreVertical size={16} />
        </button>
        
        {menuOpen && (
          <>
            <div className="los-project-row__overlay" onClick={() => setMenuOpen(false)} />
            <div className="los-project-row__menu" role="menu">
              <button onClick={() => { onView(project.id); setMenuOpen(false); }} role="menuitem">
                <Eye size={14} />
                <span>Voir détails</span>
              </button>
              <button onClick={() => { onEdit(project.id); setMenuOpen(false); }} role="menuitem">
                <Edit size={14} />
                <span>Modifier</span>
              </button>
              <button 
                onClick={() => { onDelete(project); setMenuOpen(false); }} 
                role="menuitem"
                className="los-project-row__menu-danger"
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
  <div className="los-empty-state" data-testid="projects-empty">
    <div className="los-empty-state__icon">
      <FolderKanban size={48} />
    </div>
    <h3 className="los-empty-state__title">Aucun projet</h3>
    <p className="los-empty-state__text">
      Lancez votre premier projet musical pour commencer à organiser votre travail.
    </p>
    <button className="los-empty-state__btn" onClick={onCreateClick}>
      <Plus size={18} />
      Créer un projet
    </button>
  </div>
);

// ============== MAIN COMPONENT ==============
export const ProjectsPage = () => {
  const navigate = useNavigate();
  const { token } = useAuth();
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleting, setDeleting] = useState(false);

  const fetchProjects = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const headers = token ? { Authorization: `Bearer ${token}` } : {};
      const res = await axios.get(`${API}/api/projects`, { headers });
      setProjects(res.data || []);
    } catch (err) {
      setError('Erreur lors du chargement des projets');
      console.error('Failed to fetch projects:', err);
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    fetchProjects();
  }, [fetchProjects]);

  const handleDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      const headers = token ? { Authorization: `Bearer ${token}` } : {};
      await axios.delete(`${API}/api/projects/${deleteTarget.id}`, { headers });
      setProjects(prev => prev.filter(p => p.id !== deleteTarget.id));
      setDeleteTarget(null);
    } catch (err) {
      setError('Erreur lors de la suppression');
    } finally {
      setDeleting(false);
    }
  };

  // Filter projects
  const filteredProjects = projects.filter(project => {
    const matchesSearch = !searchQuery || 
      project.title?.toLowerCase().includes(searchQuery.toLowerCase()) ||
      project.type?.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesStatus = statusFilter === 'all' || project.status === statusFilter;
    return matchesSearch && matchesStatus;
  });

  // Loading State
  if (loading) {
    return (
      <div className="los-projects los-projects--loading" data-testid="projects-loading">
        <div className="los-projects__loader">
          <Loader2 className="los-projects__spinner" />
          <span>Chargement des projets...</span>
        </div>
      </div>
    );
  }

  return (
    <div className="los-projects" data-testid="projects-page">
      {/* Page Header */}
      <div className="los-projects__header">
        <div className="los-projects__title-group">
          <h1 className="los-projects__title">Projets</h1>
          <p className="los-projects__subtitle">{projects.length} projet{projects.length !== 1 ? 's' : ''} actif{projects.length !== 1 ? 's' : ''}</p>
        </div>
        <button 
          className="los-projects__create-btn"
          onClick={() => navigate('/projects/new')}
          data-testid="create-project-btn"
        >
          <Plus size={18} />
          Nouveau projet
        </button>
      </div>

      {/* Error Alert */}
      {error && (
        <div className="los-projects__alert" role="alert" data-testid="projects-error">
          <AlertCircle size={16} />
          <span>{error}</span>
          <button onClick={() => setError(null)} aria-label="Fermer">×</button>
        </div>
      )}

      {/* Filters */}
      <div className="los-projects__filters">
        <div className="los-projects__search">
          <Search size={16} className="los-projects__search-icon" />
          <input
            type="text"
            placeholder="Rechercher un projet..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="los-projects__search-input"
            data-testid="projects-search"
          />
        </div>
        <div className="los-projects__filter">
          <Filter size={14} />
          <select 
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="los-projects__filter-select"
            data-testid="projects-filter"
          >
            <option value="all">Tous les statuts</option>
            <option value="planning">Planification</option>
            <option value="production">Production</option>
            <option value="completed">Terminé</option>
            <option value="on_hold">En pause</option>
          </select>
        </div>
      </div>

      {/* Content */}
      {filteredProjects.length > 0 ? (
        <div className="los-projects__list">
          {filteredProjects.map(project => (
            <ProjectRow
              key={project.id}
              project={project}
              onView={(id) => navigate(`/projects/${id}`)}
              onEdit={(id) => navigate(`/projects/${id}/edit`)}
              onDelete={(p) => setDeleteTarget(p)}
            />
          ))}
        </div>
      ) : projects.length === 0 ? (
        <EmptyState onCreateClick={() => navigate('/projects/new')} />
      ) : (
        <div className="los-projects__no-results">
          <Search size={24} />
          <p>Aucun résultat pour "{searchQuery}"</p>
        </div>
      )}

      {/* Delete Confirmation Dialog */}
      {deleteTarget && (
        <ConfirmDialog
          title="Supprimer le projet"
          message={`Êtes-vous sûr de vouloir supprimer "${deleteTarget.title}" ? Cette action est irréversible.`}
          onConfirm={handleDelete}
          onCancel={() => setDeleteTarget(null)}
          loading={deleting}
        />
      )}
    </div>
  );
};

export default ProjectsPage;
