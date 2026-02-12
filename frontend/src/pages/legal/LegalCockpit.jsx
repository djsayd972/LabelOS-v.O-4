/**
 * LabelOS Legal Cockpit Page — Refactored with UI Kit
 * TICKET 2: Apple-level UX, WCAG AA compliant
 */
import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { 
  Scale, FileText, Plus, Search, Filter, ChevronRight, 
  AlertCircle, Loader2, Shield, Clock, CheckCircle,
  ArrowUpRight, Calendar, User, Download
} from 'lucide-react';
import { useAuth } from '@/components/Auth';
import axios from 'axios';
import './LegalCockpit.css';

const API = process.env.REACT_APP_BACKEND_URL;

// Contract status configuration
const CONTRACT_STATUS = {
  draft: { label: 'Brouillon', color: 'gray', icon: FileText },
  pending: { label: 'En attente', color: 'yellow', icon: Clock },
  active: { label: 'Actif', color: 'green', icon: CheckCircle },
  expired: { label: 'Expiré', color: 'red', icon: AlertCircle },
};

// ============== CONTRACT ROW ==============
const ContractRow = ({ contract, onView }) => {
  const status = CONTRACT_STATUS[contract.status] || CONTRACT_STATUS.draft;
  const StatusIcon = status.icon;

  return (
    <button 
      className="los-contract-row" 
      onClick={() => onView(contract)}
      data-testid={`contract-row-${contract.id}`}
    >
      <div className="los-contract-row__icon">
        <FileText size={18} />
      </div>
      <div className="los-contract-row__info">
        <span className="los-contract-row__title">{contract.title || 'Sans titre'}</span>
        <span className="los-contract-row__meta">
          {contract.type && <span className="los-contract-row__type">{contract.type}</span>}
          {contract.party_name && (
            <>
              <span className="los-contract-row__separator">•</span>
              <User size={12} />
              <span>{contract.party_name}</span>
            </>
          )}
        </span>
      </div>
      {contract.expiry_date && (
        <div className="los-contract-row__date">
          <Calendar size={12} />
          {new Date(contract.expiry_date).toLocaleDateString('fr-FR')}
        </div>
      )}
      <div className={`los-contract-row__status los-contract-row__status--${status.color}`}>
        <StatusIcon size={12} />
        {status.label}
      </div>
      <ArrowUpRight size={14} className="los-contract-row__arrow" />
    </button>
  );
};

// ============== STAT CARD ==============
const StatCard = ({ icon: Icon, label, value, variant = 'default' }) => (
  <div className={`los-legal-stat los-legal-stat--${variant}`}>
    <div className="los-legal-stat__icon">
      <Icon size={20} />
    </div>
    <div className="los-legal-stat__content">
      <span className="los-legal-stat__value">{value}</span>
      <span className="los-legal-stat__label">{label}</span>
    </div>
  </div>
);

// ============== EMPTY STATE ==============
const EmptyState = ({ onCreateClick }) => (
  <div className="los-empty-state" data-testid="contracts-empty">
    <div className="los-empty-state__icon">
      <Scale size={48} />
    </div>
    <h3 className="los-empty-state__title">Aucun contrat</h3>
    <p className="los-empty-state__text">
      Commencez à sécuriser vos relations en créant votre premier contrat.
    </p>
    <button className="los-empty-state__btn" onClick={onCreateClick}>
      <Plus size={18} />
      Créer un contrat
    </button>
  </div>
);

// ============== MAIN COMPONENT ==============
export const LegalCockpit = () => {
  const navigate = useNavigate();
  const { token } = useAuth();
  const [contracts, setContracts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');

  const fetchContracts = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const headers = token ? { Authorization: `Bearer ${token}` } : {};
      const res = await axios.get(`${API}/api/legal/contracts`, { headers }).catch(() => ({ data: [] }));
      setContracts(res.data || []);
    } catch (err) {
      setError('Erreur lors du chargement des contrats');
      console.error('Failed to fetch contracts:', err);
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    fetchContracts();
  }, [fetchContracts]);

  // Calculate stats
  const stats = {
    total: contracts.length,
    active: contracts.filter(c => c.status === 'active').length,
    pending: contracts.filter(c => c.status === 'pending').length,
    expiring_soon: contracts.filter(c => {
      if (!c.expiry_date) return false;
      const expiry = new Date(c.expiry_date);
      const now = new Date();
      const daysUntilExpiry = (expiry - now) / (1000 * 60 * 60 * 24);
      return daysUntilExpiry > 0 && daysUntilExpiry <= 30;
    }).length,
  };

  // Filter contracts
  const filteredContracts = contracts.filter(contract => {
    const matchesSearch = !searchQuery || 
      contract.title?.toLowerCase().includes(searchQuery.toLowerCase()) ||
      contract.party_name?.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesStatus = statusFilter === 'all' || contract.status === statusFilter;
    return matchesSearch && matchesStatus;
  });

  // Loading State
  if (loading) {
    return (
      <div className="los-legal los-legal--loading" data-testid="legal-loading">
        <div className="los-legal__loader">
          <Loader2 className="los-legal__spinner" />
          <span>Chargement des contrats...</span>
        </div>
      </div>
    );
  }

  return (
    <div className="los-legal" data-testid="legal-cockpit">
      {/* Page Header */}
      <div className="los-legal__header">
        <div className="los-legal__title-group">
          <h1 className="los-legal__title">Juridique</h1>
          <p className="los-legal__subtitle">Gestion des contrats et documents légaux</p>
        </div>
        <div className="los-legal__actions">
          <button 
            className="los-legal__action-btn los-legal__action-btn--secondary"
            onClick={() => navigate('/admin/exports')}
          >
            <Download size={16} />
            Export LCX
          </button>
          <button 
            className="los-legal__action-btn"
            onClick={() => navigate('/legal-vault/new')}
            data-testid="create-contract-btn"
          >
            <Plus size={18} />
            Nouveau contrat
          </button>
        </div>
      </div>

      {/* Error Alert */}
      {error && (
        <div className="los-legal__alert" role="alert" data-testid="legal-error">
          <AlertCircle size={16} />
          <span>{error}</span>
          <button onClick={() => setError(null)} aria-label="Fermer">×</button>
        </div>
      )}

      {/* Stats Row */}
      <div className="los-legal__stats">
        <StatCard icon={FileText} label="Total contrats" value={stats.total} variant="primary" />
        <StatCard icon={CheckCircle} label="Actifs" value={stats.active} variant="success" />
        <StatCard icon={Clock} label="En attente" value={stats.pending} />
        <StatCard icon={AlertCircle} label="Expire bientôt" value={stats.expiring_soon} variant={stats.expiring_soon > 0 ? 'warning' : 'default'} />
      </div>

      {/* Filters */}
      <div className="los-legal__filters">
        <div className="los-legal__search">
          <Search size={16} className="los-legal__search-icon" />
          <input
            type="text"
            placeholder="Rechercher un contrat..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="los-legal__search-input"
            data-testid="contracts-search"
          />
        </div>
        <div className="los-legal__filter">
          <Filter size={14} />
          <select 
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="los-legal__filter-select"
            data-testid="contracts-filter"
          >
            <option value="all">Tous les statuts</option>
            <option value="draft">Brouillon</option>
            <option value="pending">En attente</option>
            <option value="active">Actif</option>
            <option value="expired">Expiré</option>
          </select>
        </div>
      </div>

      {/* Content */}
      {filteredContracts.length > 0 ? (
        <div className="los-legal__list">
          {filteredContracts.map(contract => (
            <ContractRow
              key={contract.id}
              contract={contract}
              onView={() => navigate(`/legal-vault/${contract.id}`)}
            />
          ))}
        </div>
      ) : contracts.length === 0 ? (
        <EmptyState onCreateClick={() => navigate('/legal-vault/new')} />
      ) : (
        <div className="los-legal__no-results">
          <Search size={24} />
          <p>Aucun résultat pour "{searchQuery}"</p>
        </div>
      )}

      {/* Quick Access */}
      <div className="los-legal__quick-access">
        <h3>Accès rapide</h3>
        <div className="los-legal__quick-links">
          <Link to="/legal-vault" className="los-legal__quick-link">
            <Scale size={18} />
            <span>Coffre-fort juridique</span>
            <ChevronRight size={14} />
          </Link>
          <Link to="/admin/exports" className="los-legal__quick-link">
            <Shield size={18} />
            <span>Exports certifiés LCX</span>
            <ChevronRight size={14} />
          </Link>
        </div>
      </div>
    </div>
  );
};

export default LegalCockpit;
