// LabelOS LCX - Certified Export UI
// Admin interface for creating verifiable data bundles

import { useState, useEffect } from 'react';
import { useAuth } from '../Auth';
import { 
  FileArchive, Download, CheckCircle, XCircle, Clock, 
  Shield, RefreshCw, AlertTriangle, FileText, Users, 
  Wallet, Music, FolderKanban, ScrollText
} from 'lucide-react';
import './CertifiedExport.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

// Export type configurations
const EXPORT_TYPES = [
  { value: 'audit_trail', label: 'Audit Trail', icon: ScrollText, description: 'Logs d\'audit immutables' },
  { value: 'contract_pack', label: 'Pack Contrats', icon: FileText, description: 'Contrats et signataires' },
  { value: 'work_registration', label: 'Déclaration Œuvres', icon: Music, description: 'Pour SACEM/SABAM' },
  { value: 'finance_pack', label: 'Pack Finance', icon: Wallet, description: 'Budgets et transactions' },
  { value: 'artist_portfolio', label: 'Portfolio Artiste', icon: Users, description: 'Données artiste' },
  { value: 'project_dossier', label: 'Dossier Projet', icon: FolderKanban, description: 'Historique projet' },
  { value: 'full_tenant', label: 'Export Complet', icon: FileArchive, description: 'Tout le workspace' },
];

// Redaction modes
const REDACTION_MODES = [
  { value: 'full_internal', label: 'Interne', description: 'Aucune redaction' },
  { value: 'legal_partner', label: 'Partenaire Légal', description: 'Sans données bancaires' },
  { value: 'collecting_society', label: 'SACEM/SABAM', description: 'Format sociétés de gestion' },
  { value: 'dsp_partner', label: 'DSP Partner', description: 'Sans valeurs contrats' },
  { value: 'public_audit', label: 'Audit Public', description: 'Redaction maximale' },
];

// Status badge component
const StatusBadge = ({ status }) => {
  const config = {
    pending: { color: 'yellow', icon: Clock, label: 'En attente' },
    processing: { color: 'blue', icon: RefreshCw, label: 'En cours' },
    completed: { color: 'green', icon: CheckCircle, label: 'Terminé' },
    failed: { color: 'red', icon: XCircle, label: 'Échec' },
    expired: { color: 'gray', icon: AlertTriangle, label: 'Expiré' },
  };
  
  const { color, icon: Icon, label } = config[status] || config.pending;
  
  return (
    <span className={`lcx-status ${color}`} data-testid={`export-status-${status}`}>
      <Icon size={14} />
      {label}
    </span>
  );
};

// Export card component
const ExportCard = ({ export: exp, onDownload, onVerify }) => {
  const ExportIcon = EXPORT_TYPES.find(t => t.value === exp.export_type)?.icon || FileArchive;
  const modeLabel = REDACTION_MODES.find(m => m.value === exp.mode)?.label || exp.mode;
  
  const formatSize = (bytes) => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };
  
  const formatDate = (isoString) => {
    if (!isoString) return '-';
    const date = new Date(isoString);
    return date.toLocaleDateString('fr-FR', { 
      day: '2-digit', month: '2-digit', year: 'numeric',
      hour: '2-digit', minute: '2-digit'
    });
  };
  
  return (
    <div className="lcx-export-card" data-testid={`export-card-${exp.export_id}`}>
      <div className="export-icon">
        <ExportIcon size={24} />
      </div>
      <div className="export-info">
        <div className="export-header">
          <span className="export-type">
            {EXPORT_TYPES.find(t => t.value === exp.export_type)?.label || exp.export_type}
          </span>
          <StatusBadge status={exp.status} />
        </div>
        <div className="export-meta">
          <span>Mode: {modeLabel}</span>
          <span>•</span>
          <span>{formatDate(exp.created_at)}</span>
          {exp.file_count > 0 && (
            <>
              <span>•</span>
              <span>{exp.file_count} fichiers ({formatSize(exp.total_size_bytes)})</span>
            </>
          )}
        </div>
        {exp.merkle_root && (
          <div className="export-merkle">
            <Shield size={12} />
            <span className="merkle-hash">{exp.merkle_root.substring(0, 16)}...</span>
          </div>
        )}
        {exp.error && (
          <div className="export-error">
            <AlertTriangle size={12} />
            <span>{exp.error}</span>
          </div>
        )}
      </div>
      <div className="export-actions">
        {exp.status === 'completed' && (
          <>
            <button 
              className="btn-icon" 
              onClick={() => onDownload(exp.export_id)}
              title="Télécharger"
              data-testid={`download-btn-${exp.export_id}`}
            >
              <Download size={18} />
            </button>
            <button 
              className="btn-icon verify" 
              onClick={() => onVerify(exp.export_id)}
              title="Vérifier intégrité"
              data-testid={`verify-btn-${exp.export_id}`}
            >
              <Shield size={18} />
            </button>
          </>
        )}
      </div>
    </div>
  );
};

// Verification result modal
const VerificationModal = ({ result, onClose }) => {
  if (!result) return null;
  
  return (
    <div className="lcx-modal-overlay" onClick={onClose}>
      <div className="lcx-modal" onClick={e => e.stopPropagation()} data-testid="verification-modal">
        <div className={`verification-result ${result.valid ? 'valid' : 'invalid'}`}>
          {result.valid ? (
            <CheckCircle size={48} />
          ) : (
            <XCircle size={48} />
          )}
          <h3>{result.valid ? 'Intégrité Vérifiée' : 'Intégrité Compromise'}</h3>
          <p>
            {result.valid 
              ? 'Le bundle est intact et n\'a pas été modifié.' 
              : 'Le bundle a été modifié ou est corrompu.'}
          </p>
        </div>
        
        <div className="verification-details">
          <div className="detail-row">
            <span>Fichiers vérifiés</span>
            <strong>{result.files_verified}</strong>
          </div>
          <div className="detail-row">
            <span>Merkle Root</span>
            <strong>{result.merkle_root_match ? '✓ Valide' : '✗ Invalide'}</strong>
          </div>
          {result.files_failed?.length > 0 && (
            <div className="failed-files">
              <span>Fichiers échoués:</span>
              <ul>
                {result.files_failed.map((f, i) => <li key={i}>{f}</li>)}
              </ul>
            </div>
          )}
        </div>
        
        <button className="btn-primary" onClick={onClose}>Fermer</button>
      </div>
    </div>
  );
};

// Main component
export const CertifiedExport = () => {
  const { token } = useAuth();
  const [exports, setExports] = useState([]);
  const [loading, setLoading] = useState(true);
  const [creating, setCreating] = useState(false);
  const [verificationResult, setVerificationResult] = useState(null);
  
  // Form state
  const [formOpen, setFormOpen] = useState(false);
  const [exportType, setExportType] = useState('audit_trail');
  const [mode, setMode] = useState('legal_partner');
  const [includeAudit, setIncludeAudit] = useState(true);
  
  // Fetch exports
  const fetchExports = async () => {
    if (!token) return;
    
    try {
      const res = await fetch(`${API_URL}/api/exports`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      
      if (res.ok) {
        const data = await res.json();
        setExports(data.exports || []);
      }
    } catch (err) {
      console.error('Failed to fetch exports:', err);
    } finally {
      setLoading(false);
    }
  };
  
  useEffect(() => {
    fetchExports();
    
    // Auto-refresh every 10 seconds for pending jobs
    const interval = setInterval(() => {
      if (exports.some(e => e.status === 'pending' || e.status === 'processing')) {
        fetchExports();
      }
    }, 10000);
    
    return () => clearInterval(interval);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);
  
  // Create export
  const createExport = async () => {
    if (!token) return;
    
    setCreating(true);
    try {
      const res = await fetch(`${API_URL}/api/exports`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          export_type: exportType,
          mode: mode,
          include_audit_trail: includeAudit
        })
      });
      
      if (res.ok) {
        setFormOpen(false);
        // Wait a moment then refresh
        setTimeout(fetchExports, 1000);
      } else {
        const error = await res.json();
        alert(`Erreur: ${error.detail || 'Création échouée'}`);
      }
    } catch (err) {
      console.error('Failed to create export:', err);
      alert('Erreur de connexion');
    } finally {
      setCreating(false);
    }
  };
  
  // Download export
  const downloadExport = async (exportId) => {
    if (!token) return;
    
    try {
      const res = await fetch(`${API_URL}/api/exports/${exportId}/download`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      
      if (res.ok) {
        const blob = await res.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `lcx_${exportId}.zip`;
        document.body.appendChild(a);
        a.click();
        a.remove();
        window.URL.revokeObjectURL(url);
      } else {
        alert('Téléchargement échoué');
      }
    } catch (err) {
      console.error('Download failed:', err);
      alert('Erreur de téléchargement');
    }
  };
  
  // Verify export
  const verifyExport = async (exportId) => {
    if (!token) return;
    
    try {
      const res = await fetch(`${API_URL}/api/exports/${exportId}/verify`, {
        method: 'POST',
        headers: { 'Authorization': `Bearer ${token}` }
      });
      
      if (res.ok) {
        const result = await res.json();
        setVerificationResult(result);
      } else {
        alert('Vérification échouée');
      }
    } catch (err) {
      console.error('Verification failed:', err);
      alert('Erreur de vérification');
    }
  };
  
  return (
    <div className="lcx-container" data-testid="certified-export-page">
      {/* Header */}
      <div className="lcx-header">
        <div className="header-content">
          <Shield size={32} className="header-icon" />
          <div>
            <h1>Export Certifié (LCX)</h1>
            <p>Bundles de données vérifiables pour usage légal et conformité</p>
          </div>
        </div>
        <button 
          className="btn-primary"
          onClick={() => setFormOpen(true)}
          data-testid="create-export-btn"
        >
          <FileArchive size={18} />
          Créer un Export
        </button>
      </div>
      
      {/* Create Form */}
      {formOpen && (
        <div className="lcx-form-panel" data-testid="export-form">
          <h2>Nouvel Export Certifié</h2>
          
          <div className="form-group">
            <label>Type d'export</label>
            <div className="type-grid">
              {EXPORT_TYPES.map(type => (
                <button
                  key={type.value}
                  className={`type-option ${exportType === type.value ? 'selected' : ''}`}
                  onClick={() => setExportType(type.value)}
                  data-testid={`type-${type.value}`}
                >
                  <type.icon size={20} />
                  <span className="type-label">{type.label}</span>
                  <span className="type-desc">{type.description}</span>
                </button>
              ))}
            </div>
          </div>
          
          <div className="form-group">
            <label>Mode de redaction</label>
            <select 
              value={mode} 
              onChange={e => setMode(e.target.value)}
              data-testid="mode-select"
            >
              {REDACTION_MODES.map(m => (
                <option key={m.value} value={m.value}>
                  {m.label} - {m.description}
                </option>
              ))}
            </select>
          </div>
          
          <div className="form-group checkbox">
            <label>
              <input 
                type="checkbox" 
                checked={includeAudit}
                onChange={e => setIncludeAudit(e.target.checked)}
                data-testid="include-audit-checkbox"
              />
              Inclure l'audit trail
            </label>
          </div>
          
          <div className="form-actions">
            <button 
              className="btn-secondary" 
              onClick={() => setFormOpen(false)}
              data-testid="cancel-btn"
            >
              Annuler
            </button>
            <button 
              className="btn-primary" 
              onClick={createExport}
              disabled={creating}
              data-testid="submit-export-btn"
            >
              {creating ? (
                <>
                  <RefreshCw size={16} className="spin" />
                  Création...
                </>
              ) : (
                <>
                  <Shield size={16} />
                  Générer le Bundle
                </>
              )}
            </button>
          </div>
        </div>
      )}
      
      {/* Exports List */}
      <div className="lcx-exports-section">
        <div className="section-header">
          <h2>Exports ({exports.length})</h2>
          <button className="btn-icon" onClick={fetchExports} title="Rafraîchir">
            <RefreshCw size={18} />
          </button>
        </div>
        
        {loading ? (
          <div className="loading-state">
            <RefreshCw size={24} className="spin" />
            <span>Chargement...</span>
          </div>
        ) : exports.length === 0 ? (
          <div className="empty-state">
            <FileArchive size={48} />
            <h3>Aucun export</h3>
            <p>Créez votre premier export certifié pour la conformité légale.</p>
          </div>
        ) : (
          <div className="exports-list">
            {exports.map(exp => (
              <ExportCard
                key={exp.export_id}
                export={exp}
                onDownload={downloadExport}
                onVerify={verifyExport}
              />
            ))}
          </div>
        )}
      </div>
      
      {/* Info Panel */}
      <div className="lcx-info-panel">
        <h3><Shield size={18} /> À propos de LCX</h3>
        <ul>
          <li><strong>Intégrité:</strong> Chaque bundle est scellé avec un hash SHA-256 et une racine Merkle.</li>
          <li><strong>Vérification:</strong> Utilisez <code>index.html</code> dans le ZIP pour vérifier hors ligne.</li>
          <li><strong>Redaction:</strong> Les données sensibles sont automatiquement masquées selon le mode choisi.</li>
          <li><strong>Expiration:</strong> Les bundles sont disponibles pendant 7 jours.</li>
        </ul>
      </div>
      
      {/* Verification Modal */}
      <VerificationModal 
        result={verificationResult} 
        onClose={() => setVerificationResult(null)} 
      />
    </div>
  );
};

export default CertifiedExport;
