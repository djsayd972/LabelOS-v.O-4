// DSP Ops Page - Phase C
// Release management, tracks, QC, and JTV export workflow

import React, { useState, useEffect, useCallback } from 'react';
import { 
  Disc, Music, Package, CheckCircle, AlertTriangle, XCircle, 
  Plus, Search, Filter, Download, RefreshCw, Eye, Edit, Trash2,
  ChevronDown, ChevronRight, Upload, FileText, X, PlayCircle, Loader2
} from 'lucide-react';
import './DSPOps.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

// ============== HELPER FUNCTIONS ==============

const getAuthHeaders = () => {
  const token = localStorage.getItem('labelos_token');
  return {
    'Authorization': `Bearer ${token}`,
    'Content-Type': 'application/json'
  };
};

const formatDate = (dateStr) => {
  if (!dateStr) return '-';
  return new Date(dateStr).toLocaleDateString();
};

const formatFileSize = (bytes) => {
  if (!bytes) return '0 B';
  const sizes = ['B', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(1024));
  return `${(bytes / Math.pow(1024, i)).toFixed(1)} ${sizes[i]}`;
};

const getStatusColor = (status) => {
  const colors = {
    'DRAFT': '#6b7c8d',
    'QC_FAIL': '#FF5252',
    'READY': '#00E0C6',
    'SENT': '#00BFFF',
    'LIVE': '#4CAF50'
  };
  return colors[status] || '#6b7c8d';
};

const getStatusIcon = (status) => {
  switch (status) {
    case 'READY': return <CheckCircle size={14} />;
    case 'QC_FAIL': return <XCircle size={14} />;
    case 'SENT': return <Package size={14} />;
    case 'LIVE': return <PlayCircle size={14} />;
    default: return <Edit size={14} />;
  }
};

// ============== STATS CARDS ==============

const StatsCards = ({ stats }) => (
  <div className="dsp-stats" data-testid="dsp-stats">
    <div className="stat-card">
      <Disc size={24} />
      <div>
        <span className="stat-value">{stats.total_releases || 0}</span>
        <span className="stat-label">Releases</span>
      </div>
    </div>
    <div className="stat-card">
      <Music size={24} />
      <div>
        <span className="stat-value">{stats.total_tracks || 0}</span>
        <span className="stat-label">Tracks</span>
      </div>
    </div>
    <div className="stat-card">
      <CheckCircle size={24} />
      <div>
        <span className="stat-value">{stats.ready_for_export || 0}</span>
        <span className="stat-label">Ready</span>
      </div>
    </div>
    <div className="stat-card">
      <Package size={24} />
      <div>
        <span className="stat-value">{stats.by_status?.SENT || 0}</span>
        <span className="stat-label">Sent</span>
      </div>
    </div>
  </div>
);

// ============== RELEASE LIST ==============

const ReleaseList = ({ releases, onSelect, onEdit, onDelete, selectedId, userRole }) => {
  const canDelete = ['super_admin', 'admin'].includes(userRole);
  
  return (
    <div className="releases-list" data-testid="releases-list">
      {releases.length === 0 ? (
        <div className="empty-state">
          <Disc size={48} />
          <h3>No Releases Yet</h3>
          <p>Create your first release to get started</p>
        </div>
      ) : (
        <table className="releases-table">
          <thead>
            <tr>
              <th>Title</th>
              <th>Type</th>
              <th>Status</th>
              <th>QC</th>
              <th>Tracks</th>
              <th>Release Date</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {releases.map(release => (
              <tr 
                key={release.id} 
                className={selectedId === release.id ? 'selected' : ''}
                onClick={() => onSelect(release)}
                data-testid={`release-row-${release.id}`}
              >
                <td className="release-title">
                  <Disc size={16} />
                  <span>{release.title}</span>
                </td>
                <td>
                  <span className="type-badge">{release.type}</span>
                </td>
                <td>
                  <span 
                    className="status-badge" 
                    style={{ backgroundColor: `${getStatusColor(release.status)}20`, color: getStatusColor(release.status) }}
                  >
                    {getStatusIcon(release.status)}
                    {release.status}
                  </span>
                </td>
                <td>
                  {release.qc_score !== null ? (
                    <span className={`qc-score ${release.qc_score >= 85 ? 'pass' : 'fail'}`}>
                      {release.qc_score}%
                    </span>
                  ) : '-'}
                </td>
                <td>{release.track_count || 0}</td>
                <td>{formatDate(release.release_date)}</td>
                <td className="actions-cell" onClick={e => e.stopPropagation()}>
                  <button 
                    className="action-btn view" 
                    onClick={() => onSelect(release)}
                    title="View details"
                    data-testid={`view-release-${release.id}`}
                  >
                    <Eye size={14} />
                  </button>
                  <button 
                    className="action-btn edit" 
                    onClick={() => onEdit(release)}
                    title="Edit"
                    data-testid={`edit-release-${release.id}`}
                  >
                    <Edit size={14} />
                  </button>
                  {canDelete && release.status !== 'SENT' && release.status !== 'LIVE' && (
                    <button 
                      className="action-btn delete" 
                      onClick={() => onDelete(release)}
                      title="Delete"
                      data-testid={`delete-release-${release.id}`}
                    >
                      <Trash2 size={14} />
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
};

// ============== RELEASE DETAIL PANEL ==============

const ReleaseDetailPanel = ({ 
  release, 
  tracks, 
  qcResult, 
  onClose, 
  onRunQC, 
  onExport, 
  onEditTrack,
  onDeleteTrack,
  onAddTrack,
  userRole,
  loading 
}) => {
  if (!release) return null;
  
  const canEdit = ['super_admin', 'admin', 'manager'].includes(userRole) && 
                  !['SENT', 'LIVE'].includes(release.status);
  const canExport = ['READY', 'SENT', 'LIVE'].includes(release.status) && userRole !== 'artist';
  
  return (
    <div className="release-detail-panel" data-testid="release-detail-panel">
      <div className="panel-header">
        <div className="panel-title">
          <Disc size={20} />
          <h2>{release.title}</h2>
          <span 
            className="status-badge" 
            style={{ backgroundColor: `${getStatusColor(release.status)}20`, color: getStatusColor(release.status) }}
          >
            {getStatusIcon(release.status)}
            {release.status}
          </span>
        </div>
        <button className="close-btn" onClick={onClose} data-testid="close-panel-btn">
          <X size={18} />
        </button>
      </div>
      
      <div className="panel-content">
        {/* Release Info */}
        <div className="info-section">
          <h3>Release Information</h3>
          <div className="info-grid">
            <div className="info-item">
              <label>Type</label>
              <span>{release.type}</span>
            </div>
            <div className="info-item">
              <label>Release Date</label>
              <span>{formatDate(release.release_date)}</span>
            </div>
            <div className="info-item">
              <label>UPC</label>
              <span>{release.upc || '-'}</span>
            </div>
            <div className="info-item">
              <label>Label</label>
              <span>{release.label_copy || '-'}</span>
            </div>
            <div className="info-item">
              <label>Genre</label>
              <span>{release.genre || '-'}</span>
            </div>
            <div className="info-item">
              <label>Copyright</label>
              <span>{release.copyright_line || '-'}</span>
            </div>
          </div>
        </div>
        
        {/* QC Section */}
        <div className="qc-section">
          <div className="section-header">
            <h3>Quality Check</h3>
            <button 
              className="qc-btn" 
              onClick={onRunQC}
              disabled={loading}
              data-testid="run-qc-btn"
            >
              {loading ? <Loader2 size={14} className="spin" /> : <RefreshCw size={14} />}
              Run QC
            </button>
          </div>
          
          {qcResult ? (
            <div className={`qc-result ${qcResult.passed ? 'pass' : 'fail'}`}>
              <div className="qc-score-large">
                <span className="score">{qcResult.score}%</span>
                <span className="label">{qcResult.passed ? 'PASSED' : 'FAILED'}</span>
              </div>
              
              {qcResult.missing_fields.length > 0 && (
                <div className="qc-issues">
                  <h4><XCircle size={14} /> Missing Required Fields</h4>
                  <ul>
                    {qcResult.missing_fields.map((field, i) => (
                      <li key={i}>{field}</li>
                    ))}
                  </ul>
                </div>
              )}
              
              {qcResult.warnings.length > 0 && (
                <div className="qc-warnings">
                  <h4><AlertTriangle size={14} /> Warnings</h4>
                  <ul>
                    {qcResult.warnings.map((warning, i) => (
                      <li key={i}>{warning}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          ) : (
            <p className="no-qc">No QC check performed yet. Click "Run QC" to validate.</p>
          )}
        </div>
        
        {/* Tracks Section */}
        <div className="tracks-section">
          <div className="section-header">
            <h3>Tracks ({tracks.length})</h3>
            {canEdit && (
              <button 
                className="add-track-btn" 
                onClick={onAddTrack}
                data-testid="add-track-btn"
              >
                <Plus size={14} />
                Add Track
              </button>
            )}
          </div>
          
          {tracks.length === 0 ? (
            <p className="no-tracks">No tracks added yet.</p>
          ) : (
            <div className="tracks-list">
              {tracks.map((track, index) => (
                <div key={track.id} className="track-item" data-testid={`track-${track.id}`}>
                  <div className="track-number">{track.track_number || index + 1}</div>
                  <div className="track-info">
                    <span className="track-title">{track.title}</span>
                    <span className="track-meta">
                      {track.version} • {track.duration ? `${Math.floor(track.duration / 60)}:${String(track.duration % 60).padStart(2, '0')}` : '-'} • {track.explicit ? 'Explicit' : 'Clean'}
                    </span>
                  </div>
                  <div className="track-isrc">{track.isrc || '-'}</div>
                  {track.qc_score !== null && (
                    <span className={`qc-badge ${track.qc_score >= 85 ? 'pass' : 'fail'}`}>
                      {track.qc_score}%
                    </span>
                  )}
                  {track.audio_asset_id ? (
                    <span className="audio-badge"><Music size={12} /> Audio</span>
                  ) : (
                    <span className="no-audio-badge">No Audio</span>
                  )}
                  {canEdit && (
                    <div className="track-actions">
                      <button onClick={() => onEditTrack(track)} title="Edit track">
                        <Edit size={14} />
                      </button>
                      <button onClick={() => onDeleteTrack(track)} title="Delete track">
                        <Trash2 size={14} />
                      </button>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
        
        {/* Export Section */}
        <div className="export-section">
          <h3>Export Package</h3>
          <button 
            className={`export-btn ${canExport ? '' : 'disabled'}`}
            onClick={onExport}
            disabled={!canExport || loading}
            data-testid="export-jtv-btn"
          >
            {loading ? <Loader2 size={16} className="spin" /> : <Package size={16} />}
            Export JTV Package
          </button>
          {!canExport && (
            <p className="export-note">
              {release.status === 'DRAFT' || release.status === 'QC_FAIL' 
                ? 'Release must pass QC before export.'
                : 'Export not available.'}
            </p>
          )}
        </div>
      </div>
    </div>
  );
};

// ============== CREATE/EDIT RELEASE MODAL ==============

const ReleaseModal = ({ release, artists, onSave, onClose, loading }) => {
  const [formData, setFormData] = useState({
    artist_id: release?.artist_id || '',
    title: release?.title || '',
    type: release?.type || 'single',
    release_date: release?.release_date || '',
    upc: release?.upc || '',
    label_copy: release?.label_copy || '',
    genre: release?.genre || '',
    subgenre: release?.subgenre || '',
    copyright_line: release?.copyright_line || '',
    production_line: release?.production_line || ''
  });
  
  const handleSubmit = (e) => {
    e.preventDefault();
    onSave(formData);
  };
  
  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="release-modal" onClick={e => e.stopPropagation()}>
        <div className="modal-header">
          <h2><Disc size={20} /> {release ? 'Edit Release' : 'New Release'}</h2>
          <button className="close-btn" onClick={onClose}><X size={18} /></button>
        </div>
        
        <form onSubmit={handleSubmit}>
          <div className="form-row">
            <div className="form-group">
              <label>Artist *</label>
              <select 
                value={formData.artist_id} 
                onChange={e => setFormData({...formData, artist_id: e.target.value})}
                required
                data-testid="release-artist-select"
              >
                <option value="">Select Artist</option>
                {artists.map(a => (
                  <option key={a.id} value={a.id}>{a.stage_name}</option>
                ))}
              </select>
            </div>
            <div className="form-group">
              <label>Type *</label>
              <select 
                value={formData.type} 
                onChange={e => setFormData({...formData, type: e.target.value})}
                required
                data-testid="release-type-select"
              >
                <option value="single">Single</option>
                <option value="ep">EP</option>
                <option value="album">Album</option>
              </select>
            </div>
          </div>
          
          <div className="form-group">
            <label>Title *</label>
            <input 
              type="text" 
              value={formData.title}
              onChange={e => setFormData({...formData, title: e.target.value})}
              placeholder="Release title"
              required
              data-testid="release-title-input"
            />
          </div>
          
          <div className="form-row">
            <div className="form-group">
              <label>Release Date *</label>
              <input 
                type="date" 
                value={formData.release_date}
                onChange={e => setFormData({...formData, release_date: e.target.value})}
                required
                data-testid="release-date-input"
              />
            </div>
            <div className="form-group">
              <label>UPC</label>
              <input 
                type="text" 
                value={formData.upc}
                onChange={e => setFormData({...formData, upc: e.target.value})}
                placeholder="123456789012"
                data-testid="release-upc-input"
              />
            </div>
          </div>
          
          <div className="form-row">
            <div className="form-group">
              <label>Label</label>
              <input 
                type="text" 
                value={formData.label_copy}
                onChange={e => setFormData({...formData, label_copy: e.target.value})}
                placeholder="Label name"
              />
            </div>
            <div className="form-group">
              <label>Genre</label>
              <input 
                type="text" 
                value={formData.genre}
                onChange={e => setFormData({...formData, genre: e.target.value})}
                placeholder="Pop, Rock, etc."
              />
            </div>
          </div>
          
          <div className="form-row">
            <div className="form-group">
              <label>Copyright Line</label>
              <input 
                type="text" 
                value={formData.copyright_line}
                onChange={e => setFormData({...formData, copyright_line: e.target.value})}
                placeholder="© 2025 Label Name"
              />
            </div>
            <div className="form-group">
              <label>Production Line</label>
              <input 
                type="text" 
                value={formData.production_line}
                onChange={e => setFormData({...formData, production_line: e.target.value})}
                placeholder="℗ 2025 Label Name"
              />
            </div>
          </div>
          
          <div className="modal-actions">
            <button type="button" className="cancel-btn" onClick={onClose}>Cancel</button>
            <button type="submit" className="submit-btn" disabled={loading} data-testid="save-release-btn">
              {loading ? <Loader2 size={14} className="spin" /> : null}
              {release ? 'Update Release' : 'Create Release'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

// ============== CREATE/EDIT TRACK MODAL ==============

const TrackModal = ({ track, releaseId, onSave, onClose, loading }) => {
  const [formData, setFormData] = useState({
    title: track?.title || '',
    version: track?.version || 'main',
    isrc: track?.isrc || '',
    bpm: track?.bpm || '',
    key: track?.key || '',
    duration: track?.duration || '',
    explicit: track?.explicit || false,
    track_number: track?.track_number || '',
    disc_number: track?.disc_number || 1,
    composer: track?.composer || '',
    lyricist: track?.lyricist || '',
    producer: track?.producer || ''
  });
  
  const handleSubmit = (e) => {
    e.preventDefault();
    const data = {
      ...formData,
      bpm: formData.bpm ? parseInt(formData.bpm) : null,
      duration: formData.duration ? parseInt(formData.duration) : null,
      track_number: formData.track_number ? parseInt(formData.track_number) : null,
      disc_number: parseInt(formData.disc_number) || 1
    };
    onSave(data);
  };
  
  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="track-modal" onClick={e => e.stopPropagation()}>
        <div className="modal-header">
          <h2><Music size={20} /> {track ? 'Edit Track' : 'New Track'}</h2>
          <button className="close-btn" onClick={onClose}><X size={18} /></button>
        </div>
        
        <form onSubmit={handleSubmit}>
          <div className="form-row">
            <div className="form-group">
              <label>Title *</label>
              <input 
                type="text" 
                value={formData.title}
                onChange={e => setFormData({...formData, title: e.target.value})}
                placeholder="Track title"
                required
                data-testid="track-title-input"
              />
            </div>
            <div className="form-group">
              <label>Version *</label>
              <select 
                value={formData.version} 
                onChange={e => setFormData({...formData, version: e.target.value})}
                required
                data-testid="track-version-select"
              >
                <option value="main">Main</option>
                <option value="clean">Clean</option>
                <option value="instrumental">Instrumental</option>
                <option value="acapella">Acapella</option>
                <option value="remix">Remix</option>
                <option value="other">Other</option>
              </select>
            </div>
          </div>
          
          <div className="form-row">
            <div className="form-group">
              <label>ISRC</label>
              <input 
                type="text" 
                value={formData.isrc}
                onChange={e => setFormData({...formData, isrc: e.target.value})}
                placeholder="USRC12345678"
                data-testid="track-isrc-input"
              />
            </div>
            <div className="form-group">
              <label>Duration (seconds)</label>
              <input 
                type="number" 
                value={formData.duration}
                onChange={e => setFormData({...formData, duration: e.target.value})}
                placeholder="180"
              />
            </div>
          </div>
          
          <div className="form-row">
            <div className="form-group">
              <label>BPM</label>
              <input 
                type="number" 
                value={formData.bpm}
                onChange={e => setFormData({...formData, bpm: e.target.value})}
                placeholder="120"
              />
            </div>
            <div className="form-group">
              <label>Key</label>
              <input 
                type="text" 
                value={formData.key}
                onChange={e => setFormData({...formData, key: e.target.value})}
                placeholder="C Major"
              />
            </div>
          </div>
          
          <div className="form-row">
            <div className="form-group">
              <label>Track #</label>
              <input 
                type="number" 
                value={formData.track_number}
                onChange={e => setFormData({...formData, track_number: e.target.value})}
                placeholder="1"
              />
            </div>
            <div className="form-group">
              <label>Disc #</label>
              <input 
                type="number" 
                value={formData.disc_number}
                onChange={e => setFormData({...formData, disc_number: e.target.value})}
                placeholder="1"
              />
            </div>
          </div>
          
          <div className="form-row">
            <div className="form-group">
              <label>Composer</label>
              <input 
                type="text" 
                value={formData.composer}
                onChange={e => setFormData({...formData, composer: e.target.value})}
                placeholder="Composer name"
              />
            </div>
            <div className="form-group">
              <label>Producer</label>
              <input 
                type="text" 
                value={formData.producer}
                onChange={e => setFormData({...formData, producer: e.target.value})}
                placeholder="Producer name"
              />
            </div>
          </div>
          
          <div className="form-group checkbox-group">
            <label>
              <input 
                type="checkbox" 
                checked={formData.explicit}
                onChange={e => setFormData({...formData, explicit: e.target.checked})}
              />
              Explicit Content
            </label>
          </div>
          
          <div className="modal-actions">
            <button type="button" className="cancel-btn" onClick={onClose}>Cancel</button>
            <button type="submit" className="submit-btn" disabled={loading} data-testid="save-track-btn">
              {loading ? <Loader2 size={14} className="spin" /> : null}
              {track ? 'Update Track' : 'Add Track'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

// ============== MAIN DSP OPS PAGE ==============

export const DSPOpsPage = () => {
  // State
  const [releases, setReleases] = useState([]);
  const [artists, setArtists] = useState([]);
  const [stats, setStats] = useState({});
  const [selectedRelease, setSelectedRelease] = useState(null);
  const [tracks, setTracks] = useState([]);
  const [qcResult, setQcResult] = useState(null);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);
  const [error, setError] = useState(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  
  // Modals
  const [showReleaseModal, setShowReleaseModal] = useState(false);
  const [editingRelease, setEditingRelease] = useState(null);
  const [showTrackModal, setShowTrackModal] = useState(false);
  const [editingTrack, setEditingTrack] = useState(null);
  
  // Get user role
  const userStr = localStorage.getItem('user');
  const user = userStr ? JSON.parse(userStr) : {};
  const userRole = user.role || 'viewer';
  const canCreate = ['super_admin', 'admin', 'manager'].includes(userRole);
  
  // ============== API CALLS ==============
  
  const fetchReleases = useCallback(async () => {
    try {
      let url = `${API_URL}/api/dsp-ops/releases?limit=100`;
      if (statusFilter) url += `&status=${statusFilter}`;
      if (searchTerm) url += `&search=${encodeURIComponent(searchTerm)}`;
      
      const res = await fetch(url, { headers: getAuthHeaders() });
      if (!res.ok) throw new Error('Failed to fetch releases');
      const data = await res.json();
      setReleases(data);
    } catch (err) {
      setError(err.message);
    }
  }, [statusFilter, searchTerm]);
  
  const fetchStats = useCallback(async () => {
    try {
      const res = await fetch(`${API_URL}/api/dsp-ops/stats`, { headers: getAuthHeaders() });
      if (!res.ok) throw new Error('Failed to fetch stats');
      const data = await res.json();
      setStats(data);
    } catch (err) {
      console.error('Stats error:', err);
    }
  }, []);
  
  const fetchArtists = useCallback(async () => {
    try {
      const res = await fetch(`${API_URL}/api/artists`, { headers: getAuthHeaders() });
      if (!res.ok) throw new Error('Failed to fetch artists');
      const data = await res.json();
      setArtists(data);
    } catch (err) {
      console.error('Artists error:', err);
    }
  }, []);
  
  const fetchTracks = useCallback(async (releaseId) => {
    try {
      const res = await fetch(`${API_URL}/api/dsp-ops/releases/${releaseId}/tracks`, { headers: getAuthHeaders() });
      if (!res.ok) throw new Error('Failed to fetch tracks');
      const data = await res.json();
      setTracks(data);
    } catch (err) {
      console.error('Tracks error:', err);
    }
  }, []);
  
  const fetchQCResult = useCallback(async (releaseId) => {
    try {
      const res = await fetch(`${API_URL}/api/dsp-ops/releases/${releaseId}/qc`, { headers: getAuthHeaders() });
      if (res.ok) {
        const data = await res.json();
        setQcResult(data);
      } else {
        setQcResult(null);
      }
    } catch (err) {
      setQcResult(null);
    }
  }, []);
  
  // Initial load
  useEffect(() => {
    let isMounted = true;
    
    const loadData = async () => {
      setLoading(true);
      try {
        const results = await Promise.all([fetchReleases(), fetchStats(), fetchArtists()]);
        if (isMounted) {
          setLoading(false);
        }
      } catch (err) {
        if (isMounted) {
          setLoading(false);
        }
      }
    };
    loadData();
    
    return () => {
      isMounted = false;
    };
  }, [fetchReleases, fetchStats, fetchArtists]);
  
  // When release selected
  useEffect(() => {
    let isMounted = true;
    
    if (selectedRelease) {
      fetchTracks(selectedRelease.id);
      fetchQCResult(selectedRelease.id);
    } else {
      if (isMounted) {
        setTracks([]);
        setQcResult(null);
      }
    }
    
    return () => {
      isMounted = false;
    };
  }, [selectedRelease, fetchTracks, fetchQCResult]);
  
  // ============== HANDLERS ==============
  
  const handleCreateRelease = async (data) => {
    setActionLoading(true);
    try {
      const res = await fetch(`${API_URL}/api/dsp-ops/releases`, {
        method: 'POST',
        headers: getAuthHeaders(),
        body: JSON.stringify(data)
      });
      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || 'Failed to create release');
      }
      await fetchReleases();
      await fetchStats();
      setShowReleaseModal(false);
    } catch (err) {
      setError(err.message);
    } finally {
      setActionLoading(false);
    }
  };
  
  const handleUpdateRelease = async (data) => {
    setActionLoading(true);
    try {
      const res = await fetch(`${API_URL}/api/dsp-ops/releases/${editingRelease.id}`, {
        method: 'PATCH',
        headers: getAuthHeaders(),
        body: JSON.stringify(data)
      });
      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || 'Failed to update release');
      }
      const updated = await res.json();
      setReleases(releases.map(r => r.id === updated.id ? updated : r));
      if (selectedRelease?.id === updated.id) {
        setSelectedRelease(updated);
      }
      setShowReleaseModal(false);
      setEditingRelease(null);
    } catch (err) {
      setError(err.message);
    } finally {
      setActionLoading(false);
    }
  };
  
  const handleDeleteRelease = async (release) => {
    if (!window.confirm(`Delete release "${release.title}"? This cannot be undone.`)) return;
    
    setActionLoading(true);
    try {
      const res = await fetch(`${API_URL}/api/dsp-ops/releases/${release.id}`, {
        method: 'DELETE',
        headers: getAuthHeaders()
      });
      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || 'Failed to delete release');
      }
      setReleases(releases.filter(r => r.id !== release.id));
      if (selectedRelease?.id === release.id) {
        setSelectedRelease(null);
      }
      await fetchStats();
    } catch (err) {
      setError(err.message);
    } finally {
      setActionLoading(false);
    }
  };
  
  const handleCreateTrack = async (data) => {
    setActionLoading(true);
    try {
      const res = await fetch(`${API_URL}/api/dsp-ops/releases/${selectedRelease.id}/tracks`, {
        method: 'POST',
        headers: getAuthHeaders(),
        body: JSON.stringify(data)
      });
      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || 'Failed to create track');
      }
      await fetchTracks(selectedRelease.id);
      await fetchReleases();
      await fetchStats();
      setShowTrackModal(false);
    } catch (err) {
      setError(err.message);
    } finally {
      setActionLoading(false);
    }
  };
  
  const handleUpdateTrack = async (data) => {
    setActionLoading(true);
    try {
      const res = await fetch(`${API_URL}/api/dsp-ops/releases/${selectedRelease.id}/tracks/${editingTrack.id}`, {
        method: 'PATCH',
        headers: getAuthHeaders(),
        body: JSON.stringify(data)
      });
      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || 'Failed to update track');
      }
      await fetchTracks(selectedRelease.id);
      setShowTrackModal(false);
      setEditingTrack(null);
    } catch (err) {
      setError(err.message);
    } finally {
      setActionLoading(false);
    }
  };
  
  const handleDeleteTrack = async (track) => {
    if (!window.confirm(`Delete track "${track.title}"?`)) return;
    
    setActionLoading(true);
    try {
      const res = await fetch(`${API_URL}/api/dsp-ops/releases/${selectedRelease.id}/tracks/${track.id}`, {
        method: 'DELETE',
        headers: getAuthHeaders()
      });
      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || 'Failed to delete track');
      }
      await fetchTracks(selectedRelease.id);
      await fetchReleases();
      await fetchStats();
    } catch (err) {
      setError(err.message);
    } finally {
      setActionLoading(false);
    }
  };
  
  const handleRunQC = async () => {
    if (!selectedRelease) return;
    
    setActionLoading(true);
    try {
      const res = await fetch(`${API_URL}/api/dsp-ops/releases/${selectedRelease.id}/qc`, {
        method: 'POST',
        headers: getAuthHeaders()
      });
      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || 'QC failed');
      }
      const qc = await res.json();
      setQcResult(qc);
      await fetchReleases();
      // Update selected release status
      const updatedRelease = releases.find(r => r.id === selectedRelease.id);
      if (updatedRelease) {
        setSelectedRelease({...selectedRelease, status: qc.passed ? 'READY' : 'QC_FAIL', qc_score: qc.score});
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setActionLoading(false);
    }
  };
  
  const handleExport = async () => {
    if (!selectedRelease) return;
    
    setActionLoading(true);
    try {
      const res = await fetch(`${API_URL}/api/dsp-ops/releases/${selectedRelease.id}/export/jtv`, {
        method: 'POST',
        headers: getAuthHeaders()
      });
      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || 'Export failed');
      }
      const exportData = await res.json();
      
      // Download the file
      if (exportData.download_url) {
        window.open(`${API_URL}${exportData.download_url}`, '_blank');
      }
      
      // Update release status
      await fetchReleases();
      setSelectedRelease({...selectedRelease, status: 'SENT'});
      
      alert(`Export package created: ${exportData.filename}`);
    } catch (err) {
      setError(err.message);
    } finally {
      setActionLoading(false);
    }
  };
  
  // ============== RENDER ==============
  
  if (loading) {
    return (
      <div className="dsp-ops-loading" data-testid="dsp-loading">
        <Loader2 size={32} className="spin" />
        <p>Loading DSP Ops...</p>
      </div>
    );
  }
  
  return (
    <div className="dsp-ops-page" data-testid="dsp-ops-page">
      {/* Header */}
      <div className="dsp-header">
        <div className="dsp-title">
          <Package size={28} />
          <div>
            <h1>DSP Ops</h1>
            <p>Release management and distribution</p>
          </div>
        </div>
        {canCreate && (
          <button 
            className="create-btn" 
            onClick={() => { setEditingRelease(null); setShowReleaseModal(true); }}
            data-testid="create-release-btn"
          >
            <Plus size={16} />
            New Release
          </button>
        )}
      </div>
      
      {/* Stats */}
      <StatsCards stats={stats} />
      
      {/* Error */}
      {error && (
        <div className="dsp-error">
          <AlertTriangle size={16} />
          <span>{error}</span>
          <button onClick={() => setError(null)}><X size={14} /></button>
        </div>
      )}
      
      {/* Filters */}
      <div className="dsp-filters">
        <div className="search-box">
          <Search size={16} />
          <input 
            type="text" 
            placeholder="Search releases..." 
            value={searchTerm}
            onChange={e => setSearchTerm(e.target.value)}
            data-testid="release-search-input"
          />
        </div>
        <div className="filter-dropdown">
          <Filter size={16} />
          <select 
            value={statusFilter} 
            onChange={e => setStatusFilter(e.target.value)}
            data-testid="status-filter-select"
          >
            <option value="">All Status</option>
            <option value="DRAFT">Draft</option>
            <option value="QC_FAIL">QC Failed</option>
            <option value="READY">Ready</option>
            <option value="SENT">Sent</option>
            <option value="LIVE">Live</option>
          </select>
        </div>
        <button className="refresh-btn" onClick={fetchReleases} title="Refresh">
          <RefreshCw size={16} />
        </button>
      </div>
      
      {/* Main Content */}
      <div className={`dsp-content ${selectedRelease ? 'with-panel' : ''}`}>
        <ReleaseList 
          releases={releases}
          onSelect={setSelectedRelease}
          onEdit={(release) => { setEditingRelease(release); setShowReleaseModal(true); }}
          onDelete={handleDeleteRelease}
          selectedId={selectedRelease?.id}
          userRole={userRole}
        />
        
        {selectedRelease && (
          <ReleaseDetailPanel 
            release={selectedRelease}
            tracks={tracks}
            qcResult={qcResult}
            onClose={() => setSelectedRelease(null)}
            onRunQC={handleRunQC}
            onExport={handleExport}
            onEditTrack={(track) => { setEditingTrack(track); setShowTrackModal(true); }}
            onDeleteTrack={handleDeleteTrack}
            onAddTrack={() => { setEditingTrack(null); setShowTrackModal(true); }}
            userRole={userRole}
            loading={actionLoading}
          />
        )}
      </div>
      
      {/* Modals */}
      {showReleaseModal && (
        <ReleaseModal 
          release={editingRelease}
          artists={artists}
          onSave={editingRelease ? handleUpdateRelease : handleCreateRelease}
          onClose={() => { setShowReleaseModal(false); setEditingRelease(null); }}
          loading={actionLoading}
        />
      )}
      
      {showTrackModal && selectedRelease && (
        <TrackModal 
          track={editingTrack}
          releaseId={selectedRelease.id}
          onSave={editingTrack ? handleUpdateTrack : handleCreateTrack}
          onClose={() => { setShowTrackModal(false); setEditingTrack(null); }}
          loading={actionLoading}
        />
      )}
    </div>
  );
};

export default DSPOpsPage;
