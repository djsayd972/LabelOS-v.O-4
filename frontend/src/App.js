import { useState, useEffect, useCallback } from "react";
import "@/App.css";
import { BrowserRouter, Routes, Route, NavLink, useLocation } from "react-router-dom";
import axios from "axios";
import { 
  Music, Users, FolderKanban, Handshake, FileText, 
  LayoutDashboard, Plus, RefreshCw, ChevronRight,
  Activity, TrendingUp, Clock, CheckCircle2
} from "lucide-react";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

// ============== API HELPERS ==============
const api = {
  getDashboardStats: () => axios.get(`${API}/dashboard/stats`),
  getArtists: () => axios.get(`${API}/artists`),
  createArtist: (data) => axios.post(`${API}/artists`, data),
  getProjects: () => axios.get(`${API}/projects`),
  createProject: (data) => axios.post(`${API}/projects`, data),
  getPartners: () => axios.get(`${API}/partners`),
  createPartner: (data) => axios.post(`${API}/partners`, data),
  getDocuments: () => axios.get(`${API}/documents`),
  createDocument: (data) => axios.post(`${API}/documents`, data),
  testDb: () => axios.get(`${API}/db/test`),
};

// ============== SIDEBAR ==============
const Sidebar = () => {
  const location = useLocation();
  const navItems = [
    { path: "/", icon: LayoutDashboard, label: "Dashboard" },
    { path: "/artists", icon: Music, label: "Artists" },
    { path: "/projects", icon: FolderKanban, label: "Projects" },
    { path: "/partners", icon: Handshake, label: "Partners" },
    { path: "/documents", icon: FileText, label: "Documents" },
  ];

  return (
    <aside className="sidebar" data-testid="sidebar">
      <div className="sidebar-header">
        <div className="logo-container">
          <img src="/labelos-logo.png" alt="LabelOS" className="logo-image" />
          <span className="logo-text">LabelOS</span>
        </div>
        <span className="version-badge">v1.0</span>
      </div>
      <nav className="sidebar-nav">
        {navItems.map((item) => (
          <NavLink
            key={item.path}
            to={item.path}
            className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}
            data-testid={`nav-${item.label.toLowerCase()}`}
          >
            <item.icon size={20} />
            <span>{item.label}</span>
            {location.pathname === item.path && <ChevronRight size={16} className="nav-arrow" />}
          </NavLink>
        ))}
      </nav>
      <div className="sidebar-footer">
        <div className="db-status" data-testid="db-status">
          <CheckCircle2 size={14} className="status-icon" />
          <span>MongoDB Connected</span>
        </div>
      </div>
    </aside>
  );
};

// ============== STAT CARD ==============
const StatCard = ({ icon: Icon, label, value, trend, color }) => (
  <div className={`stat-card ${color}`} data-testid={`stat-${label.toLowerCase().replace(/\s/g, '-')}`}>
    <div className="stat-icon-wrapper">
      <Icon size={24} />
    </div>
    <div className="stat-content">
      <span className="stat-value">{value}</span>
      <span className="stat-label">{label}</span>
    </div>
    {trend && (
      <div className="stat-trend">
        <TrendingUp size={14} />
        <span>{trend}</span>
      </div>
    )}
  </div>
);

// ============== DASHBOARD ==============
const Dashboard = () => {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [dbTest, setDbTest] = useState(null);

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const [statsRes, dbRes] = await Promise.all([
        api.getDashboardStats(),
        api.testDb()
      ]);
      setStats(statsRes.data);
      setDbTest(dbRes.data);
    } catch (err) {
      console.error("Failed to fetch dashboard data:", err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  if (loading) {
    return (
      <div className="loading-container" data-testid="loading">
        <RefreshCw className="spin" size={32} />
        <span>Loading LabelOS...</span>
      </div>
    );
  }

  return (
    <div className="dashboard" data-testid="dashboard">
      <header className="page-header">
        <div>
          <h1>Dashboard</h1>
          <p className="subtitle">Welcome to LabelOS — Your Label Management System</p>
        </div>
        <button onClick={fetchData} className="btn-refresh" data-testid="refresh-btn">
          <RefreshCw size={18} />
          Refresh
        </button>
      </header>

      <div className="stats-grid">
        <StatCard icon={Music} label="Total Artists" value={stats?.total_artists || 0} color="purple" />
        <StatCard icon={FolderKanban} label="Total Projects" value={stats?.total_projects || 0} color="blue" />
        <StatCard icon={Handshake} label="Total Partners" value={stats?.total_partners || 0} color="teal" />
        <StatCard icon={FileText} label="Total Documents" value={stats?.total_documents || 0} color="orange" />
        <StatCard icon={Users} label="Active Artists" value={stats?.active_artists || 0} color="green" />
        <StatCard icon={Activity} label="Projects In Progress" value={stats?.projects_in_progress || 0} color="pink" />
      </div>

      <div className="dashboard-grid">
        <section className="card activity-card">
          <h3><Clock size={18} /> Recent Activity</h3>
          <div className="activity-list">
            {stats?.recent_activity?.length > 0 ? (
              stats.recent_activity.map((item, i) => (
                <div key={i} className="activity-item">
                  <span className={`activity-type ${item.type}`}>{item.type}</span>
                  <span className="activity-name">{item.name}</span>
                  <span className="activity-action">{item.action}</span>
                </div>
              ))
            ) : (
              <p className="empty-state">No recent activity. Start by adding artists or projects!</p>
            )}
          </div>
        </section>

        <section className="card db-card">
          <h3><CheckCircle2 size={18} /> Database Status</h3>
          <div className="db-info">
            <div className="db-row">
              <span>Connection:</span>
              <span className={`status ${dbTest?.db_connected ? 'connected' : 'disconnected'}`}>
                {dbTest?.db_connected ? 'Connected' : 'Disconnected'}
              </span>
            </div>
            <div className="db-row">
              <span>Test Write:</span>
              <span className="status connected">{dbTest?.test_write ? 'Success' : 'Pending'}</span>
            </div>
            <div className="db-row">
              <span>Collections:</span>
              <span>artists, projects, partners, documents</span>
            </div>
          </div>
        </section>
      </div>
    </div>
  );
};

// ============== GENERIC LIST PAGE ==============
const ListPage = ({ title, icon: Icon, fetchFn, createFn, fields, entityName }) => {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [formData, setFormData] = useState({});

  const fetchItems = useCallback(async () => {
    setLoading(true);
    try {
      const res = await fetchFn();
      setItems(res.data);
    } catch (err) {
      console.error(`Failed to fetch ${entityName}:`, err);
    } finally {
      setLoading(false);
    }
  }, [fetchFn, entityName]);

  useEffect(() => {
    fetchItems();
  }, [fetchItems]);

  const handleCreate = async (e) => {
    e.preventDefault();
    try {
      await createFn(formData);
      setShowForm(false);
      setFormData({});
      fetchItems();
    } catch (err) {
      console.error(`Failed to create ${entityName}:`, err);
    }
  };

  return (
    <div className="list-page" data-testid={`${entityName}-page`}>
      <header className="page-header">
        <div>
          <h1><Icon size={28} /> {title}</h1>
          <p className="subtitle">{items.length} {entityName} in database</p>
        </div>
        <div className="header-actions">
          <button onClick={fetchItems} className="btn-secondary" data-testid="refresh-list">
            <RefreshCw size={18} />
          </button>
          <button onClick={() => setShowForm(!showForm)} className="btn-primary" data-testid="add-new">
            <Plus size={18} />
            Add {entityName.slice(0, -1)}
          </button>
        </div>
      </header>

      {showForm && (
        <form onSubmit={handleCreate} className="create-form card" data-testid="create-form">
          <h3>Create New {entityName.slice(0, -1)}</h3>
          <div className="form-grid">
            {fields.map((field) => (
              <div key={field.name} className="form-group">
                <label>{field.label}</label>
                <input
                  type={field.type || "text"}
                  placeholder={field.placeholder}
                  value={formData[field.name] || ""}
                  onChange={(e) => setFormData({ ...formData, [field.name]: e.target.value })}
                  required={field.required}
                  data-testid={`input-${field.name}`}
                />
              </div>
            ))}
          </div>
          <div className="form-actions">
            <button type="button" onClick={() => setShowForm(false)} className="btn-secondary">Cancel</button>
            <button type="submit" className="btn-primary" data-testid="submit-create">Create</button>
          </div>
        </form>
      )}

      {loading ? (
        <div className="loading-container">
          <RefreshCw className="spin" size={24} />
        </div>
      ) : items.length > 0 ? (
        <div className="items-grid">
          {items.map((item) => (
            <div key={item.id} className="item-card card" data-testid={`item-${item.id}`}>
              <div className="item-header">
                <h4>{item[fields[0].name]}</h4>
                <span className={`status-badge ${item.status}`}>{item.status}</span>
              </div>
              <div className="item-details">
                {fields.slice(1, 4).map((field) => (
                  item[field.name] && (
                    <div key={field.name} className="detail-row">
                      <span className="detail-label">{field.label}:</span>
                      <span className="detail-value">{item[field.name]}</span>
                    </div>
                  )
                ))}
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="empty-state card">
          <Icon size={48} className="empty-icon" />
          <h3>No {entityName} yet</h3>
          <p>Click "Add {entityName.slice(0, -1)}" to create your first entry</p>
        </div>
      )}
    </div>
  );
};

// ============== PAGE CONFIGS ==============
const artistFields = [
  { name: "stage_name", label: "Stage Name", required: true, placeholder: "e.g., DJ Sayd" },
  { name: "legal_name", label: "Legal Name", placeholder: "Full legal name" },
  { name: "main_genre", label: "Main Genre", placeholder: "e.g., Afrobeats" },
  { name: "country", label: "Country", placeholder: "e.g., France" },
  { name: "email", label: "Email", type: "email", placeholder: "artist@email.com" },
  { name: "status", label: "Status", placeholder: "active / inactive" },
];

const projectFields = [
  { name: "title", label: "Title", required: true, placeholder: "Project title" },
  { name: "type", label: "Type", placeholder: "album / single / EP" },
  { name: "status", label: "Status", placeholder: "planning / production / release" },
  { name: "description", label: "Description", placeholder: "Project description" },
];

const partnerFields = [
  { name: "name", label: "Name", required: true, placeholder: "Partner name" },
  { name: "type", label: "Type", placeholder: "media / sponsor / institution" },
  { name: "email", label: "Email", type: "email", placeholder: "contact@partner.com" },
  { name: "country", label: "Country", placeholder: "Country" },
  { name: "status", label: "Status", placeholder: "active / inactive" },
];

const documentFields = [
  { name: "title", label: "Title", required: true, placeholder: "Document title" },
  { name: "status", label: "Status", placeholder: "draft / review / final" },
  { name: "version", label: "Version", placeholder: "1.0" },
  { name: "description", label: "Description", placeholder: "Document description" },
];

// ============== MAIN APP ==============
function App() {
  return (
    <BrowserRouter>
      <div className="app-container">
        <Sidebar />
        <main className="main-content">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/artists" element={
              <ListPage title="Artists" icon={Music} fetchFn={api.getArtists} createFn={api.createArtist} fields={artistFields} entityName="artists" />
            } />
            <Route path="/projects" element={
              <ListPage title="Projects" icon={FolderKanban} fetchFn={api.getProjects} createFn={api.createProject} fields={projectFields} entityName="projects" />
            } />
            <Route path="/partners" element={
              <ListPage title="Partners" icon={Handshake} fetchFn={api.getPartners} createFn={api.createPartner} fields={partnerFields} entityName="partners" />
            } />
            <Route path="/documents" element={
              <ListPage title="Documents" icon={FileText} fetchFn={api.getDocuments} createFn={api.createDocument} fields={documentFields} entityName="documents" />
            } />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
}

export default App;
