// Artist Dashboard for LabelOS
// Focused UI for artists: projects, tasks, uploads
import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { useAuth } from './Auth';
import {
  FolderKanban, Upload, CheckSquare, Clock, AlertCircle,
  ChevronRight, FileText, Music, Calendar, RefreshCw
} from 'lucide-react';

const API = process.env.REACT_APP_BACKEND_URL;

// ============== ARTIST DASHBOARD ==============
export const ArtistDashboard = () => {
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const { user } = useAuth();
  const navigate = useNavigate();

  const fetchProjects = useCallback(async () => {
    try {
      const res = await axios.get(`${API}/api/projects`);
      setProjects(res.data);
    } catch (err) {
      setError('Failed to load projects');
      console.error(err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchProjects();
  }, [fetchProjects]);

  const getStatusColor = (status) => {
    const colors = {
      planning: '#00BFFF',
      production: '#FFB800',
      postprod: '#9B59B6',
      released: '#00C896',
      archived: '#6b7c8d'
    };
    return colors[status] || '#8b9cb3';
  };

  if (loading) {
    return (
      <div className="artist-dashboard-loading" data-testid="artist-dashboard-loading">
        <div className="cyber-loader"></div>
        <span>Loading your projects...</span>
      </div>
    );
  }

  return (
    <div className="artist-dashboard" data-testid="artist-dashboard">
      {/* Welcome Header */}
      <div className="artist-header">
        <div className="artist-welcome">
          <h1>Welcome back, {user?.artist_name || user?.name}</h1>
          <p>Here's what's happening with your projects</p>
        </div>
        <button className="refresh-btn" onClick={fetchProjects}>
          <RefreshCw size={18} />
        </button>
      </div>

      {error && (
        <div className="artist-error">
          <AlertCircle size={16} />
          <span>{error}</span>
        </div>
      )}

      {/* Quick Stats */}
      <div className="artist-stats">
        <div className="stat-card">
          <FolderKanban size={24} />
          <div>
            <span className="stat-value">{projects.length}</span>
            <span className="stat-label">Projects</span>
          </div>
        </div>
        <div className="stat-card">
          <Clock size={24} />
          <div>
            <span className="stat-value">{projects.filter(p => p.status === 'production').length}</span>
            <span className="stat-label">In Progress</span>
          </div>
        </div>
        <div className="stat-card">
          <CheckSquare size={24} />
          <div>
            <span className="stat-value">{projects.filter(p => p.status === 'released').length}</span>
            <span className="stat-label">Released</span>
          </div>
        </div>
      </div>

      {/* Projects List */}
      <div className="artist-section">
        <h2><FolderKanban size={20} /> My Projects</h2>
        
        {projects.length === 0 ? (
          <div className="empty-state">
            <Music size={48} />
            <p>No projects assigned yet</p>
            <span>Your label will add you to projects soon</span>
          </div>
        ) : (
          <div className="project-list">
            {projects.map(project => (
              <div 
                key={project.id} 
                className="project-card"
                onClick={() => navigate(`/projects/${project.id}`)}
                data-testid={`project-card-${project.id}`}
              >
                <div className="project-info">
                  <h3>{project.title}</h3>
                  <p>{project.type}</p>
                </div>
                <div className="project-meta">
                  <span 
                    className="status-badge"
                    style={{ backgroundColor: `${getStatusColor(project.status)}20`, color: getStatusColor(project.status) }}
                  >
                    {project.status}
                  </span>
                  {project.end_date && (
                    <span className="due-date">
                      <Calendar size={14} />
                      {new Date(project.end_date).toLocaleDateString()}
                    </span>
                  )}
                </div>
                <ChevronRight size={18} className="chevron" />
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Tasks Section (Placeholder) */}
      <div className="artist-section">
        <h2><CheckSquare size={20} /> My Tasks</h2>
        <div className="tasks-placeholder">
          <p>Task management coming soon</p>
          <span>You'll be able to track and validate tasks here</span>
        </div>
      </div>

      {/* Upload Section (Placeholder) */}
      <div className="artist-section">
        <h2><Upload size={20} /> Upload Assets</h2>
        <div className="upload-placeholder">
          <div className="upload-dropzone">
            <Upload size={32} />
            <p>Asset upload coming soon</p>
            <span>Drag & drop audio files, artwork, and documents</span>
          </div>
        </div>
      </div>
    </div>
  );
};

// ============== PROJECT DETAIL FOR ARTISTS ==============
export const ArtistProjectView = ({ projectId }) => {
  const [project, setProject] = useState(null);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    const fetchProject = async () => {
      try {
        const res = await axios.get(`${API}/api/projects/${projectId}`);
        setProject(res.data);
      } catch (err) {
        console.error('Failed to load project:', err);
      } finally {
        setLoading(false);
      }
    };
    fetchProject();
  }, [projectId]);

  if (loading) {
    return <div className="loading">Loading...</div>;
  }

  if (!project) {
    return <div className="not-found">Project not found</div>;
  }

  return (
    <div className="artist-project-view" data-testid="artist-project-view">
      <button className="back-btn" onClick={() => navigate('/')}>
        ← Back to Dashboard
      </button>
      
      <div className="project-header">
        <h1>{project.title}</h1>
        <span className="project-type">{project.type}</span>
      </div>

      <div className="project-details">
        <div className="detail-row">
          <span className="label">Status</span>
          <span className="value">{project.status}</span>
        </div>
        {project.start_date && (
          <div className="detail-row">
            <span className="label">Start Date</span>
            <span className="value">{new Date(project.start_date).toLocaleDateString()}</span>
          </div>
        )}
        {project.end_date && (
          <div className="detail-row">
            <span className="label">Target Release</span>
            <span className="value">{new Date(project.end_date).toLocaleDateString()}</span>
          </div>
        )}
        {project.description && (
          <div className="detail-row full">
            <span className="label">Description</span>
            <span className="value">{project.description}</span>
          </div>
        )}
      </div>

      {/* Documents placeholder */}
      <div className="project-section">
        <h2><FileText size={18} /> Documents</h2>
        <p className="placeholder-text">Documents will appear here</p>
      </div>
    </div>
  );
};

export default { ArtistDashboard, ArtistProjectView };
