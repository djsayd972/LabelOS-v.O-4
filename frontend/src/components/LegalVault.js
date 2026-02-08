// Legal Vault Module for LabelOS
// Phase B: Document management with access levels and audit logging
import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { useAuth } from './Auth';
import {
  FileText, Upload, Download, Trash2, Search, Filter,
  Shield, Clock, AlertCircle, CheckCircle2, Loader2, Eye,
  Lock, Users, User, FolderOpen, X, ChevronDown
} from 'lucide-react';

const API = process.env.REACT_APP_BACKEND_URL;

// ============== CONSTANTS ==============
const CATEGORIES = [
  { value: 'contract', label: 'Contract', icon: FileText },
  { value: 'id', label: 'ID Document', icon: User },
  { value: 'iban', label: 'IBAN/Banking', icon: Lock },
  { value: 'invoice', label: 'Invoice', icon: FileText },
  { value: 'legal', label: 'Legal', icon: Shield },
  { value: 'other', label: 'Other', icon: FolderOpen }
];

const ACCESS_LEVELS = [
  { value: 'admin_only', label: 'Admin Only', icon: Lock, color: '#FF5252' },
  { value: 'management', label: 'Management', icon: Shield, color: '#FFB800' },
  { value: 'artist_self', label: 'Artist Only', icon: User, color: '#00BFFF' },
  { value: 'team', label: 'Team', icon: Users, color: '#00C896' }
];

const RETENTION_POLICIES = [
  { value: 'permanent', label: 'Permanent' },
  { value: '7_years', label: '7 Years' },
  { value: '5_years', label: '5 Years' },
  { value: '3_years', label: '3 Years' },
  { value: '1_year', label: '1 Year' },
  { value: 'project_end', label: 'Project End' },
  { value: 'contract_end', label: 'Contract End' }
];

// ============== MAIN LEGAL VAULT PAGE ==============
export const LegalVaultPage = () => {
  const [documents, setDocuments] = useState([]);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [searchTerm, setSearchTerm] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('');
  const [showUploadModal, setShowUploadModal] = useState(false);
  const { user } = useAuth();
  const navigate = useNavigate();

  const canUpload = user?.role !== 'viewer';
  const canDelete = ['admin', 'super_admin'].includes(user?.role);
  const canSetAdminOnly = ['admin', 'super_admin'].includes(user?.role);

  const fetchDocuments = useCallback(async () => {
    try {
      const params = new URLSearchParams();
      if (searchTerm) params.append('search', searchTerm);
      if (categoryFilter) params.append('category', categoryFilter);
      
      const [docsRes, statsRes] = await Promise.all([
        axios.get(`${API}/api/legal-vault/documents?${params}`),
        axios.get(`${API}/api/legal-vault/stats`)
      ]);
      
      setDocuments(docsRes.data);
      setStats(statsRes.data);
    } catch (err) {
      setError('Failed to load documents');
      console.error(err);
    } finally {
      setLoading(false);
    }
  }, [searchTerm, categoryFilter]);

  useEffect(() => {
    fetchDocuments();
  }, [fetchDocuments]);

  const handleDownload = async (doc) => {
    try {
      const response = await axios.get(
        `${API}/api/legal-vault/documents/${doc.id}/download`,
        { responseType: 'blob' }
      );
      
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', doc.filename);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      setError('Download failed');
      console.error(err);
    }
  };

  const handleDelete = async (doc) => {
    if (!window.confirm(`Are you sure you want to delete "${doc.filename}"?`)) {
      return;
    }
    
    try {
      await axios.delete(`${API}/api/legal-vault/documents/${doc.id}`);
      fetchDocuments();
    } catch (err) {
      setError('Delete failed');
      console.error(err);
    }
  };

  const formatFileSize = (bytes) => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };

  const getAccessLevelBadge = (level) => {
    const config = ACCESS_LEVELS.find(a => a.value === level) || ACCESS_LEVELS[3];
    const Icon = config.icon;
    return (
      <span 
        className="access-badge"
        style={{ backgroundColor: `${config.color}20`, color: config.color }}
      >
        <Icon size={12} />
        {config.label}
      </span>
    );
  };

  const getCategoryIcon = (category) => {
    const config = CATEGORIES.find(c => c.value === category) || CATEGORIES[5];
    const Icon = config.icon;
    return <Icon size={16} />;
  };

  if (loading) {
    return (
      <div className="legal-vault-loading" data-testid="legal-vault-loading">
        <Loader2 className="spin" size={32} />
        <span>Loading Legal Vault...</span>
      </div>
    );
  }

  return (
    <div className="legal-vault-page" data-testid="legal-vault-page">
      {/* Header */}
      <div className="vault-header">
        <div className="vault-title">
          <Shield size={28} />
          <div>
            <h1>Legal Vault</h1>
            <p>Secure document storage with access control</p>
          </div>
        </div>
        
        {canUpload && (
          <button 
            className="upload-btn"
            onClick={() => setShowUploadModal(true)}
            data-testid="upload-document-btn"
          >
            <Upload size={18} />
            Upload Document
          </button>
        )}
      </div>

      {/* Stats */}
      {stats && (
        <div className="vault-stats">
          <div className="stat-card">
            <FileText size={20} />
            <div>
              <span className="stat-value">{stats.total_documents}</span>
              <span className="stat-label">Documents</span>
            </div>
          </div>
          <div className="stat-card">
            <FolderOpen size={20} />
            <div>
              <span className="stat-value">{stats.total_size_mb} MB</span>
              <span className="stat-label">Total Size</span>
            </div>
          </div>
          {Object.entries(stats.by_category || {}).slice(0, 3).map(([cat, count]) => (
            <div className="stat-card" key={cat}>
              {getCategoryIcon(cat)}
              <div>
                <span className="stat-value">{count}</span>
                <span className="stat-label">{cat}</span>
              </div>
            </div>
          ))}
        </div>
      )}

      {error && (
        <div className="vault-error">
          <AlertCircle size={16} />
          <span>{error}</span>
          <button onClick={() => setError('')}><X size={14} /></button>
        </div>
      )}

      {/* Filters */}
      <div className="vault-filters">
        <div className="search-box">
          <Search size={18} />
          <input
            type="text"
            placeholder="Search documents..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            data-testid="search-documents"
          />
        </div>
        
        <div className="filter-dropdown">
          <Filter size={16} />
          <select
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
            data-testid="filter-category"
          >
            <option value="">All Categories</option>
            {CATEGORIES.map(cat => (
              <option key={cat.value} value={cat.value}>{cat.label}</option>
            ))}
          </select>
        </div>
      </div>

      {/* Documents List */}
      <div className="documents-list">
        {documents.length === 0 ? (
          <div className="empty-state">
            <FileText size={48} />
            <h3>No documents found</h3>
            <p>Upload your first document to get started</p>
          </div>
        ) : (
          <table className="documents-table" data-testid="documents-table">
            <thead>
              <tr>
                <th>Document</th>
                <th>Category</th>
                <th>Access Level</th>
                <th>Size</th>
                <th>Created</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {documents.map(doc => (
                <tr key={doc.id} data-testid={`document-row-${doc.id}`}>
                  <td className="doc-name">
                    {getCategoryIcon(doc.category)}
                    <span>{doc.filename}</span>
                  </td>
                  <td className="doc-category">
                    <span className="category-badge">{doc.category}</span>
                  </td>
                  <td className="doc-access">
                    {getAccessLevelBadge(doc.access_level)}
                  </td>
                  <td className="doc-size">{formatFileSize(doc.size)}</td>
                  <td className="doc-date">
                    {new Date(doc.created_at).toLocaleDateString()}
                  </td>
                  <td className="doc-actions">
                    <button 
                      className="action-btn view"
                      onClick={() => handleDownload(doc)}
                      title="Download"
                      data-testid={`download-${doc.id}`}
                    >
                      <Download size={16} />
                    </button>
                    {canDelete && (
                      <button 
                        className="action-btn delete"
                        onClick={() => handleDelete(doc)}
                        title="Delete"
                        data-testid={`delete-${doc.id}`}
                      >
                        <Trash2 size={16} />
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {/* Upload Modal */}
      {showUploadModal && (
        <UploadDocumentModal
          onClose={() => setShowUploadModal(false)}
          onSuccess={() => {
            setShowUploadModal(false);
            fetchDocuments();
          }}
          canSetAdminOnly={canSetAdminOnly}
          userRole={user?.role}
        />
      )}
    </div>
  );
};

// ============== UPLOAD MODAL ==============
const UploadDocumentModal = ({ onClose, onSuccess, canSetAdminOnly, userRole }) => {
  const [file, setFile] = useState(null);
  const [category, setCategory] = useState('other');
  const [ownerType, setOwnerType] = useState('workspace');
  const [ownerId, setOwnerId] = useState('');
  const [accessLevel, setAccessLevel] = useState(userRole === 'artist' ? 'artist_self' : 'management');
  const [retentionPolicy, setRetentionPolicy] = useState('permanent');
  const [description, setDescription] = useState('');
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!file) {
      setError('Please select a file');
      return;
    }

    setUploading(true);
    setError('');

    const formData = new FormData();
    formData.append('file', file);
    formData.append('owner_type', ownerType);
    if (ownerId) formData.append('owner_id', ownerId);
    formData.append('category', category);
    formData.append('retention_policy', retentionPolicy);
    formData.append('access_level', accessLevel);
    if (description) formData.append('description', description);

    try {
      await axios.post(`${API}/api/legal-vault/documents`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      onSuccess();
    } catch (err) {
      setError(err.response?.data?.detail || 'Upload failed');
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="upload-modal" onClick={e => e.stopPropagation()} data-testid="upload-modal">
        <div className="modal-header">
          <h2><Upload size={20} /> Upload Document</h2>
          <button className="close-btn" onClick={onClose}><X size={20} /></button>
        </div>

        <form onSubmit={handleSubmit}>
          {error && (
            <div className="modal-error">
              <AlertCircle size={16} />
              <span>{error}</span>
            </div>
          )}

          {/* File Input */}
          <div className="form-group">
            <label>File *</label>
            <div className="file-input-wrapper">
              <input
                type="file"
                onChange={(e) => setFile(e.target.files[0])}
                data-testid="file-input"
              />
              {file && <span className="file-name">{file.name}</span>}
            </div>
          </div>

          {/* Category */}
          <div className="form-group">
            <label>Category *</label>
            <select 
              value={category} 
              onChange={(e) => setCategory(e.target.value)}
              data-testid="category-select"
            >
              {CATEGORIES.map(cat => (
                <option key={cat.value} value={cat.value}>{cat.label}</option>
              ))}
            </select>
          </div>

          {/* Owner Type */}
          <div className="form-group">
            <label>Owner Type *</label>
            <select 
              value={ownerType} 
              onChange={(e) => setOwnerType(e.target.value)}
              data-testid="owner-type-select"
              disabled={userRole === 'artist'}
            >
              <option value="workspace">Workspace</option>
              <option value="artist">Artist</option>
              <option value="project">Project</option>
              <option value="partner">Partner</option>
              <option value="user">User</option>
            </select>
          </div>

          {/* Owner ID (conditional) */}
          {ownerType !== 'workspace' && (
            <div className="form-group">
              <label>Owner ID *</label>
              <input
                type="text"
                value={ownerId}
                onChange={(e) => setOwnerId(e.target.value)}
                placeholder="Enter owner ID"
                data-testid="owner-id-input"
              />
            </div>
          )}

          {/* Access Level */}
          <div className="form-group">
            <label>Access Level *</label>
            <select 
              value={accessLevel} 
              onChange={(e) => setAccessLevel(e.target.value)}
              data-testid="access-level-select"
              disabled={userRole === 'artist'}
            >
              {ACCESS_LEVELS.filter(level => {
                if (level.value === 'admin_only' && !canSetAdminOnly) return false;
                if (userRole === 'artist' && level.value !== 'artist_self') return false;
                return true;
              }).map(level => (
                <option key={level.value} value={level.value}>{level.label}</option>
              ))}
            </select>
          </div>

          {/* Retention Policy */}
          <div className="form-group">
            <label>Retention Policy *</label>
            <select 
              value={retentionPolicy} 
              onChange={(e) => setRetentionPolicy(e.target.value)}
              data-testid="retention-select"
            >
              {RETENTION_POLICIES.map(policy => (
                <option key={policy.value} value={policy.value}>{policy.label}</option>
              ))}
            </select>
          </div>

          {/* Description */}
          <div className="form-group">
            <label>Description</label>
            <textarea
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Optional description..."
              rows={3}
              data-testid="description-input"
            />
          </div>

          <div className="modal-actions">
            <button type="button" className="cancel-btn" onClick={onClose}>
              Cancel
            </button>
            <button 
              type="submit" 
              className="submit-btn" 
              disabled={uploading}
              data-testid="submit-upload"
            >
              {uploading ? <Loader2 className="spin" size={16} /> : <Upload size={16} />}
              {uploading ? 'Uploading...' : 'Upload Document'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

export default LegalVaultPage;
