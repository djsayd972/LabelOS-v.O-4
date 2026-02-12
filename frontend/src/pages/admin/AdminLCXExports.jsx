/**
 * LabelOS Admin LCX Exports Page — Refactored with UI Kit
 * TICKET 2: Apple-level UX, WCAG AA compliant
 */
import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { 
  Shield, Download, RefreshCw, ChevronRight, 
  AlertCircle, Loader2, CheckCircle, Clock, XCircle,
  FileArchive, Calendar, Database, Hash, Eye
} from 'lucide-react';
import { useAuth } from '@/components/Auth';
import axios from 'axios';
import './AdminLCXExports.css';

const API = process.env.REACT_APP_BACKEND_URL;

// Export status configuration
const EXPORT_STATUS = {
  pending: { label: 'En cours', color: 'yellow', icon: Clock },
  completed: { label: 'Terminé', color: 'green', icon: CheckCircle },
  failed: { label: 'Échoué', color: 'red', icon: XCircle },
};

// ============== EXPORT ROW ==============
const ExportRow = ({ exportItem, onDownload, onVerify }) => {
  const status = EXPORT_STATUS[exportItem.status] || EXPORT_STATUS.pending;
  const StatusIcon = status.icon;
  const isCompleted = exportItem.status === 'completed';

  return (
    <div className="los-export-row" data-testid={`export-row-${exportItem.job_id}`}>
      <div className="los-export-row__icon">
        <FileArchive size={20} />
      </div>
      <div className="los-export-row__info">
        <span className="los-export-row__id">
          <Hash size={12} />
          {exportItem.job_id?.substring(0, 8) || 'N/A'}
        </span>
        <span className="los-export-row__meta">
          <Calendar size={12} />
          {exportItem.created_at ? new Date(exportItem.created_at).toLocaleString('fr-FR') : 'N/A'}
        </span>
      </div>
      <div className={`los-export-row__status los-export-row__status--${status.color}`}>
        <StatusIcon size={12} />
        {status.label}
      </div>
      <div className="los-export-row__actions">
        {isCompleted && (
          <>
            <button 
              className="los-export-row__action"
              onClick={() => onVerify(exportItem)}
              title="Vérifier l'intégrité"
            >
              <Eye size={16} />
            </button>
            <button 
              className="los-export-row__action los-export-row__action--primary"
              onClick={() => onDownload(exportItem)}
              title="Télécharger"
            >
              <Download size={16} />
            </button>
          </>
        )}
      </div>
    </div>
  );
};

// ============== VERIFY MODAL ==============
const VerifyModal = ({ exportItem, onClose, token }) => {
  const [verifying, setVerifying] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  const handleVerify = async () => {
    setVerifying(true);
    setError(null);
    try {
      const headers = token ? { Authorization: `Bearer ${token}` } : {};
      const res = await axios.get(`${API}/api/exports/${exportItem.job_id}/verify`, { headers });
      setResult(res.data);
    } catch (err) {
      setError('Erreur lors de la vérification');
    } finally {
      setVerifying(false);
    }
  };

  useEffect(() => {
    handleVerify();
  }, []);

  return (
    <div className="los-modal-overlay" onClick={onClose}>
      <div className="los-modal" onClick={e => e.stopPropagation()}>
        <div className="los-modal__header">
          <Shield size={24} className="los-modal__header-icon" />
          <h2>Vérification LCX</h2>
        </div>
        
        <div className="los-modal__content">
          {verifying && (
            <div className="los-modal__loading">
              <Loader2 className="los-modal__spinner" />
              <span>Vérification de l'intégrité...</span>
            </div>
          )}
          
          {error && (
            <div className="los-modal__error">
              <AlertCircle size={16} />
              <span>{error}</span>
            </div>
          )}
          
          {result && (
            <div className="los-modal__result">
              <div className={`los-modal__status ${result.valid ? 'los-modal__status--valid' : 'los-modal__status--invalid'}`}>
                {result.valid ? <CheckCircle size={20} /> : <XCircle size={20} />}
                <span>{result.valid ? 'Export vérifié' : 'Vérification échouée'}</span>
              </div>
              
              {result.manifest && (
                <div className="los-modal__details">
                  <div className="los-modal__detail">
                    <span className="los-modal__detail-label">Tenant ID</span>
                    <span className="los-modal__detail-value">{result.manifest.tenant_id}</span>
                  </div>
                  <div className="los-modal__detail">
                    <span className="los-modal__detail-label">Version</span>
                    <span className="los-modal__detail-value">{result.manifest.export_version}</span>
                  </div>
                  <div className="los-modal__detail">
                    <span className="los-modal__detail-label">Collections</span>
                    <span className="los-modal__detail-value">{result.manifest.collections?.length || 0}</span>
                  </div>
                  <div className="los-modal__detail">
                    <span className="los-modal__detail-label">Merkle Root</span>
                    <code className="los-modal__detail-code">{result.manifest.merkle_root?.substring(0, 16)}...</code>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
        
        <div className="los-modal__footer">
          <button className="los-modal__btn" onClick={onClose}>
            Fermer
          </button>
        </div>
      </div>
    </div>
  );
};

// ============== EMPTY STATE ==============
const EmptyState = ({ onCreateClick }) => (
  <div className="los-empty-state" data-testid="exports-empty">
    <div className="los-empty-state__icon">
      <Shield size={48} />
    </div>
    <h3 className="los-empty-state__title">Aucun export</h3>
    <p className="los-empty-state__text">
      Les exports certifiés LCX garantissent l'intégrité et la portabilité de vos données.
    </p>
    <button className="los-empty-state__btn" onClick={onCreateClick}>
      <Download size={18} />
      Créer un export LCX
    </button>
  </div>
);

// ============== MAIN COMPONENT ==============
export const AdminLCXExports = () => {
  const navigate = useNavigate();
  const { token } = useAuth();
  const [exports, setExports] = useState([]);
  const [loading, setLoading] = useState(true);
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState(null);
  const [verifyTarget, setVerifyTarget] = useState(null);

  const fetchExports = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const headers = token ? { Authorization: `Bearer ${token}` } : {};
      const res = await axios.get(`${API}/api/exports`, { headers });
      setExports(res.data?.exports || res.data || []);
    } catch (err) {
      setError('Erreur lors du chargement des exports');
      console.error('Failed to fetch exports:', err);
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    fetchExports();
  }, [fetchExports]);

  const handleCreateExport = async () => {
    setCreating(true);
    setError(null);
    try {
      const headers = { 
        Authorization: `Bearer ${token}`,
        'Content-Type': 'application/json'
      };
      await axios.post(`${API}/api/exports`, {}, { headers });
      await fetchExports();
    } catch (err) {
      setError(err.response?.data?.detail || 'Erreur lors de la création de l\'export');
    } finally {
      setCreating(false);
    }
  };

  const handleDownload = async (exportItem) => {
    try {
      const headers = { Authorization: `Bearer ${token}` };
      const res = await axios.get(`${API}/api/exports/${exportItem.job_id}/download`, { 
        headers,
        responseType: 'blob'
      });
      
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `lcx-export-${exportItem.job_id}.zip`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      setError('Erreur lors du téléchargement');
    }
  };

  // Loading State
  if (loading) {
    return (
      <div className="los-lcx los-lcx--loading" data-testid="lcx-loading">
        <div className="los-lcx__loader">
          <Loader2 className="los-lcx__spinner" />
          <span>Chargement des exports...</span>
        </div>
      </div>
    );
  }

  return (
    <div className="los-lcx" data-testid="admin-lcx-exports">
      {/* Page Header */}
      <div className="los-lcx__header">
        <div className="los-lcx__title-group">
          <div className="los-lcx__badge">
            <Shield size={16} />
            Admin
          </div>
          <h1 className="los-lcx__title">Exports Certifiés LCX</h1>
          <p className="los-lcx__subtitle">
            LabelOS Certified Export — Bundles de données vérifiables et souverains
          </p>
        </div>
        <div className="los-lcx__actions">
          <button 
            className="los-lcx__action-btn los-lcx__action-btn--secondary"
            onClick={fetchExports}
            disabled={loading}
          >
            <RefreshCw size={16} className={loading ? 'los-lcx__action-spin' : ''} />
            Actualiser
          </button>
          <button 
            className="los-lcx__action-btn"
            onClick={handleCreateExport}
            disabled={creating}
            data-testid="create-export-btn"
          >
            {creating ? (
              <>
                <Loader2 size={16} className="los-lcx__action-spin" />
                Création...
              </>
            ) : (
              <>
                <Download size={18} />
                Nouvel export
              </>
            )}
          </button>
        </div>
      </div>

      {/* Info Banner */}
      <div className="los-lcx__info">
        <Database size={18} />
        <div>
          <strong>Qu'est-ce que LCX ?</strong>
          <p>
            Les exports certifiés LCX incluent toutes vos données avec une vérification 
            cryptographique (Merkle root) garantissant leur intégrité et authenticité.
          </p>
        </div>
      </div>

      {/* Error Alert */}
      {error && (
        <div className="los-lcx__alert" role="alert" data-testid="lcx-error">
          <AlertCircle size={16} />
          <span>{error}</span>
          <button onClick={() => setError(null)} aria-label="Fermer">×</button>
        </div>
      )}

      {/* Content */}
      {exports.length > 0 ? (
        <div className="los-lcx__list">
          <div className="los-lcx__list-header">
            <span>Export ID</span>
            <span>Date</span>
            <span>Statut</span>
            <span>Actions</span>
          </div>
          {exports.map(exportItem => (
            <ExportRow
              key={exportItem.job_id}
              exportItem={exportItem}
              onDownload={handleDownload}
              onVerify={(item) => setVerifyTarget(item)}
            />
          ))}
        </div>
      ) : (
        <EmptyState onCreateClick={handleCreateExport} />
      )}

      {/* Verify Modal */}
      {verifyTarget && (
        <VerifyModal 
          exportItem={verifyTarget} 
          onClose={() => setVerifyTarget(null)} 
          token={token}
        />
      )}
    </div>
  );
};

export default AdminLCXExports;
