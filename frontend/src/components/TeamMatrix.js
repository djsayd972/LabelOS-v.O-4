// Team Matrix Component for LabelOS
// Admin page to view and import organization matrix
import React, { useState, useEffect, useCallback } from "react";
import axios from "axios";
import {
  Users, Building2, UserPlus, Upload, RefreshCw, ChevronDown, ChevronRight,
  Shield, Eye, Edit3, Briefcase, Music, DollarSign, Handshake,
  CheckCircle2, Clock, AlertCircle, Search, Filter, X
} from "lucide-react";
import "./TeamMatrix.css";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const getAuthHeaders = () => {
  const token = localStorage.getItem("labelos_token");
  return { Authorization: `Bearer ${token}` };
};

// Role icons and colors
const ROLE_CONFIG = {
  SYSTEM_ADMIN: { icon: Shield, color: "#ff5252", label: "System Admin" },
  LABEL_ADMIN: { icon: Shield, color: "#ff9800", label: "Label Admin" },
  OPS_MANAGER: { icon: Briefcase, color: "#2196f3", label: "Ops Manager" },
  CREATIVE_USER: { icon: Edit3, color: "#9c27b0", label: "Creative" },
  ARTIST_USER: { icon: Music, color: "#00E0C6", label: "Artist" },
  FINANCE_RESTRICT: { icon: DollarSign, color: "#f44336", label: "Finance" },
  PARTNER_VIEW: { icon: Handshake, color: "#607d8b", label: "Partner" }
};

// Status badges
const StatusBadge = ({ status }) => {
  const config = {
    ACTIVE: { icon: CheckCircle2, color: "#4caf50", label: "Active" },
    INVITED: { icon: Clock, color: "#ff9800", label: "Invited" },
    INACTIVE: { icon: AlertCircle, color: "#9e9e9e", label: "Inactive" }
  };
  const s = config[status] || config.INVITED;
  const Icon = s.icon;
  return (
    <span className="status-badge" style={{ color: s.color }}>
      <Icon size={12} />
      {s.label}
    </span>
  );
};

// Role badge
const RoleBadge = ({ role }) => {
  const config = ROLE_CONFIG[role] || ROLE_CONFIG.PARTNER_VIEW;
  const Icon = config.icon;
  return (
    <span className="role-badge" style={{ backgroundColor: `${config.color}20`, color: config.color }}>
      <Icon size={12} />
      {config.label}
    </span>
  );
};

// Team card component
const TeamCard = ({ team, members, contacts, expanded, onToggle }) => {
  const total = members.length + contacts.length;
  
  return (
    <div className="team-card" data-testid={`team-${team.id}`}>
      <div className="team-header" onClick={onToggle}>
        <div className="team-info">
          {expanded ? <ChevronDown size={18} /> : <ChevronRight size={18} />}
          <span className="team-name">{team.name}</span>
          <span className="team-category">{team.category}</span>
        </div>
        <div className="team-counts">
          <span className="count-badge members">{members.length} members</span>
          <span className="count-badge contacts">{contacts.length} contacts</span>
        </div>
      </div>
      
      {expanded && (
        <div className="team-content">
          {members.length > 0 && (
            <div className="member-section">
              <h4><Users size={14} /> Team Members</h4>
              <div className="member-list">
                {members.map(m => (
                  <div key={m.id} className="member-row" data-testid={`member-${m.id}`}>
                    <div className="member-avatar">
                      {m.display_name?.charAt(0).toUpperCase()}
                    </div>
                    <div className="member-info">
                      <span className="member-name">{m.display_name}</span>
                      <span className="member-role">{m.role_title || m.metadata?.role || "-"}</span>
                    </div>
                    <RoleBadge role={m.system_role} />
                    <StatusBadge status={m.status} />
                  </div>
                ))}
              </div>
            </div>
          )}
          
          {contacts.length > 0 && (
            <div className="contact-section">
              <h4><Building2 size={14} /> External Contacts</h4>
              <div className="contact-list">
                {contacts.map(c => (
                  <div key={c.id} className="contact-row" data-testid={`contact-${c.id}`}>
                    <div className="contact-avatar">
                      <Building2 size={16} />
                    </div>
                    <div className="contact-info">
                      <span className="contact-name">{c.display_name}</span>
                      <span className="contact-role">{c.role || "-"}</span>
                    </div>
                    {c.contacts?.length > 0 && (
                      <span className="contact-people">
                        {c.contacts.join(", ")}
                      </span>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}
          
          {total === 0 && (
            <div className="empty-team">No members or contacts in this team</div>
          )}
        </div>
      )}
    </div>
  );
};

// Import Modal
const ImportModal = ({ onClose, onSuccess }) => {
  const [jsonInput, setJsonInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [result, setResult] = useState(null);
  
  const handleImport = async () => {
    setLoading(true);
    setError(null);
    setResult(null);
    
    try {
      const data = JSON.parse(jsonInput);
      
      // Get current workspace ID
      const meRes = await axios.get(`${API}/auth/me`, { headers: getAuthHeaders() });
      const workspaceId = meRes.data.tenant_id;
      
      const response = await axios.post(
        `${API}/admin/workspaces/${workspaceId}/import-org-matrix`,
        data,
        { headers: getAuthHeaders() }
      );
      
      setResult(response.data);
      
      if (response.data.success) {
        setTimeout(() => {
          onSuccess();
        }, 2000);
      }
    } catch (err) {
      if (err instanceof SyntaxError) {
        setError("Invalid JSON format");
      } else {
        setError(err.response?.data?.detail || "Import failed");
      }
    } finally {
      setLoading(false);
    }
  };
  
  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content import-modal" onClick={e => e.stopPropagation()}>
        <div className="modal-header">
          <h2><Upload size={20} /> Import Organization Matrix</h2>
          <button className="close-btn" onClick={onClose}><X size={20} /></button>
        </div>
        
        <div className="modal-body">
          {error && (
            <div className="error-message">
              <AlertCircle size={16} />
              {error}
            </div>
          )}
          
          {result && (
            <div className={`result-message ${result.success ? "success" : "error"}`}>
              <h4>{result.success ? "✅ Import Successful!" : "❌ Import Failed"}</h4>
              <div className="result-stats">
                <span>Teams: {result.teams_created}</span>
                <span>Users: {result.users_created}</span>
                <span>Artists: {result.artists_updated}</span>
                <span>Contacts: {result.contacts_created}</span>
              </div>
              {result.missing_people?.length > 0 && (
                <div className="missing-list">
                  <strong>Missing ({result.missing_people.length}):</strong>
                  <ul>
                    {result.missing_people.map((p, i) => <li key={i}>{p}</li>)}
                  </ul>
                </div>
              )}
            </div>
          )}
          
          {!result && (
            <>
              <p className="import-instructions">
                Paste the complete organization JSON below. The import is <strong>ALL OR NOTHING</strong>: 
                if any record fails, the entire import will be rolled back.
              </p>
              
              <textarea
                className="json-input"
                value={jsonInput}
                onChange={e => setJsonInput(e.target.value)}
                placeholder='{"workspace": {...}, "teams": [...], "people": [...]}'
                rows={15}
                data-testid="import-json-input"
              />
            </>
          )}
        </div>
        
        <div className="modal-actions">
          <button className="btn-cancel" onClick={onClose}>
            {result ? "Close" : "Cancel"}
          </button>
          {!result && (
            <button 
              className="btn-primary" 
              onClick={handleImport} 
              disabled={loading || !jsonInput.trim()}
              data-testid="import-submit-btn"
            >
              {loading ? "Importing..." : "Import Matrix"}
            </button>
          )}
        </div>
      </div>
    </div>
  );
};

// Main Team Matrix Page
export const TeamMatrixPage = () => {
  const [teams, setTeams] = useState([]);
  const [profiles, setProfiles] = useState([]);
  const [contacts, setContacts] = useState([]);
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [expandedTeams, setExpandedTeams] = useState({});
  const [showImportModal, setShowImportModal] = useState(false);
  const [filter, setFilter] = useState({ role: "", status: "", search: "" });
  const [userRole, setUserRole] = useState(null);
  
  useEffect(() => {
    let isMounted = true;
    
    const fetchData = async () => {
      setLoading(true);
      try {
        const [teamsRes, profilesRes, contactsRes, summaryRes, meRes] = await Promise.all([
          axios.get(`${API}/admin/teams`, { headers: getAuthHeaders() }),
          axios.get(`${API}/admin/user-profiles`, { headers: getAuthHeaders() }),
          axios.get(`${API}/admin/external-contacts`, { headers: getAuthHeaders() }),
          axios.get(`${API}/admin/team-matrix-summary`, { headers: getAuthHeaders() }),
          axios.get(`${API}/auth/me`, { headers: getAuthHeaders() })
        ]);
        
        if (!isMounted) return;
        
        setTeams(teamsRes.data.teams || []);
        setProfiles(profilesRes.data.profiles || []);
        setContacts(contactsRes.data.contacts || []);
        setSummary(summaryRes.data);
        setUserRole(meRes.data.role);
        
        // Expand first team by default
        if (teamsRes.data.teams?.length > 0) {
          setExpandedTeams({ [teamsRes.data.teams[0].id]: true });
        }
      } catch (err) {
        if (isMounted) console.error("Failed to fetch team data:", err);
      } finally {
        if (isMounted) setLoading(false);
      }
    };
    
    fetchData();
    
    return () => {
      isMounted = false;
    };
  }, []);
  
  const refetchData = useCallback(async () => {
    setLoading(true);
    try {
      const [teamsRes, profilesRes, contactsRes, summaryRes, meRes] = await Promise.all([
        axios.get(`${API}/admin/teams`, { headers: getAuthHeaders() }),
        axios.get(`${API}/admin/user-profiles`, { headers: getAuthHeaders() }),
        axios.get(`${API}/admin/external-contacts`, { headers: getAuthHeaders() }),
        axios.get(`${API}/admin/team-matrix-summary`, { headers: getAuthHeaders() }),
        axios.get(`${API}/auth/me`, { headers: getAuthHeaders() })
      ]);
      
      setTeams(teamsRes.data.teams || []);
      setProfiles(profilesRes.data.profiles || []);
      setContacts(contactsRes.data.contacts || []);
      setSummary(summaryRes.data);
      setUserRole(meRes.data.role);
      
      if (teamsRes.data.teams?.length > 0) {
        setExpandedTeams({ [teamsRes.data.teams[0].id]: true });
      }
    } catch (err) {
      console.error("Failed to fetch team data:", err);
    } finally {
      setLoading(false);
    }
  }, []);
  
  const toggleTeam = (teamId) => {
    setExpandedTeams(prev => ({ ...prev, [teamId]: !prev[teamId] }));
  };
  
  const expandAll = () => {
    const expanded = {};
    teams.forEach(t => expanded[t.id] = true);
    setExpandedTeams(expanded);
  };
  
  const collapseAll = () => {
    setExpandedTeams({});
  };
  
  const getMembersForTeam = (teamId) => {
    return profiles.filter(p => {
      if (p.team_id !== teamId) return false;
      if (filter.role && p.system_role !== filter.role) return false;
      if (filter.status && p.status !== filter.status) return false;
      if (filter.search && !p.display_name?.toLowerCase().includes(filter.search.toLowerCase())) return false;
      return true;
    });
  };
  
  const getContactsForTeam = (teamId) => {
    return contacts.filter(c => {
      if (c.team_id !== teamId) return false;
      if (filter.search && !c.display_name?.toLowerCase().includes(filter.search.toLowerCase())) return false;
      return true;
    });
  };
  
  const canImport = userRole === "admin" || userRole === "super_admin";
  
  if (loading) {
    return <div className="loading-state">Loading Team Matrix...</div>;
  }
  
  return (
    <div className="team-matrix-page" data-testid="team-matrix-page">
      <div className="page-header">
        <div className="header-left">
          <Users size={24} />
          <h1>Team Matrix</h1>
          {summary && (
            <span className="total-count">
              {summary.totals?.total || 0} total
            </span>
          )}
        </div>
        <div className="header-actions">
          <button className="btn-secondary" onClick={refetchData}>
            <RefreshCw size={16} />
          </button>
          <button className="btn-secondary" onClick={expandAll}>Expand All</button>
          <button className="btn-secondary" onClick={collapseAll}>Collapse All</button>
          {canImport && (
            <button 
              className="btn-primary" 
              onClick={() => setShowImportModal(true)}
              data-testid="import-matrix-btn"
            >
              <Upload size={16} />
              Import JSON
            </button>
          )}
        </div>
      </div>
      
      {/* Summary Stats */}
      {summary && (
        <div className="summary-stats">
          <div className="stat-card">
            <span className="stat-value">{summary.totals?.teams || 0}</span>
            <span className="stat-label">Teams</span>
          </div>
          <div className="stat-card">
            <span className="stat-value">{summary.totals?.profiles || 0}</span>
            <span className="stat-label">Members</span>
          </div>
          <div className="stat-card">
            <span className="stat-value">{summary.totals?.external_contacts || 0}</span>
            <span className="stat-label">Contacts</span>
          </div>
          <div className="stat-card">
            <span className="stat-value">{summary.by_status?.ACTIVE || 0}</span>
            <span className="stat-label">Active</span>
          </div>
          <div className="stat-card">
            <span className="stat-value">{summary.by_status?.INVITED || 0}</span>
            <span className="stat-label">Invited</span>
          </div>
        </div>
      )}
      
      {/* Filters */}
      <div className="filters-bar">
        <div className="search-input">
          <Search size={16} />
          <input
            type="text"
            placeholder="Search members..."
            value={filter.search}
            onChange={e => setFilter({ ...filter, search: e.target.value })}
            data-testid="team-search-input"
          />
        </div>
        <select
          value={filter.role}
          onChange={e => setFilter({ ...filter, role: e.target.value })}
          data-testid="role-filter"
        >
          <option value="">All Roles</option>
          {Object.entries(ROLE_CONFIG).map(([key, val]) => (
            <option key={key} value={key}>{val.label}</option>
          ))}
        </select>
        <select
          value={filter.status}
          onChange={e => setFilter({ ...filter, status: e.target.value })}
          data-testid="status-filter"
        >
          <option value="">All Status</option>
          <option value="ACTIVE">Active</option>
          <option value="INVITED">Invited</option>
          <option value="INACTIVE">Inactive</option>
        </select>
      </div>
      
      {/* Teams List */}
      {teams.length === 0 ? (
        <div className="empty-state">
          <Users size={48} />
          <h3>No teams yet</h3>
          <p>Import your organization matrix to get started</p>
          {canImport && (
            <button className="btn-primary" onClick={() => setShowImportModal(true)}>
              <Upload size={16} /> Import Matrix
            </button>
          )}
        </div>
      ) : (
        <div className="teams-list">
          {teams.map(team => (
            <TeamCard
              key={team.id}
              team={team}
              members={getMembersForTeam(team.id)}
              contacts={getContactsForTeam(team.id)}
              expanded={expandedTeams[team.id]}
              onToggle={() => toggleTeam(team.id)}
            />
          ))}
        </div>
      )}
      
      {/* Import Modal */}
      {showImportModal && (
        <ImportModal
          onClose={() => setShowImportModal(false)}
          onSuccess={() => {
            setShowImportModal(false);
            fetchData();
          }}
        />
      )}
    </div>
  );
};

export default TeamMatrixPage;
