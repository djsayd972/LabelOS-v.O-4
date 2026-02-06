import { useState, useEffect, useCallback } from "react";
import "@/App.css";
import { BrowserRouter, Routes, Route, NavLink, useLocation } from "react-router-dom";
import axios from "axios";
import { 
  Music, Users, FolderKanban, Handshake, FileText, 
  LayoutDashboard, Plus, RefreshCw, ChevronRight, ChevronDown,
  Activity, Clock, Database, Search, Bell, Settings,
  Home, TrendingUp, Eye, Download, MoreHorizontal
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

// ============== HEADER ==============
const Header = () => {
  return (
    <header className="main-header" data-testid="header">
      <div className="search-container">
        <Search size={18} className="search-icon" />
        <input type="text" placeholder="Search..." className="search-input" data-testid="search-input" />
      </div>
      <div className="header-right">
        <div className="db-indicator" data-testid="db-indicator">
          <span className="db-dot"></span>
          <span>Database Online</span>
        </div>
        <button className="header-btn">
          <Bell size={18} />
        </button>
        <button className="header-btn">
          <Settings size={18} />
        </button>
        <div className="user-profile" data-testid="user-profile">
          <div className="user-avatar">
            <span>DS</span>
          </div>
          <span className="user-name">DJ Sayd</span>
          <ChevronDown size={16} />
        </div>
      </div>
    </header>
  );
};

// ============== SIDEBAR ==============
const Sidebar = () => {
  const location = useLocation();
  const navItems = [
    { path: "/", icon: Home, label: "Label Os" },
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
          <span className="logo-text">LABEL OS</span>
        </div>
      </div>
      <nav className="sidebar-nav">
        {navItems.map((item) => (
          <NavLink
            key={item.path}
            to={item.path}
            className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}
            data-testid={`nav-${item.label.toLowerCase().replace(' ', '-')}`}
          >
            <item.icon size={18} />
            <span>{item.label}</span>
          </NavLink>
        ))}
      </nav>
      <div className="sidebar-decoration">
        <div className="cube-decoration"></div>
      </div>
    </aside>
  );
};

// ============== CYBER STAT CARD ==============
const CyberStatCard = ({ icon: Icon, label, value, variant = "default" }) => (
  <div className={`cyber-stat-card ${variant}`} data-testid={`stat-${label.toLowerCase().replace(/\s/g, '-')}`}>
    <div className="cyber-card-inner">
      <div className="cyber-icon-box">
        <Icon size={28} />
      </div>
      <div className="cyber-stat-value">{value}</div>
      <div className="cyber-stat-label">{label}</div>
    </div>
    <div className="cyber-card-glow"></div>
    <div className="cyber-card-border"></div>
  </div>
);

// ============== ACTIVITY FEED ==============
const ActivityFeed = ({ activities }) => (
  <div className="cyber-card activity-feed" data-testid="activity-feed">
    <div className="cyber-card-header">
      <h3><Clock size={16} /> Recent Activity</h3>
      <button className="cyber-link">SEE EARLIER <ChevronRight size={14} /></button>
    </div>
    <div className="activity-list">
      {activities?.length > 0 ? activities.map((item, i) => (
        <div key={i} className="activity-item">
          <span className="activity-user">DJ Sayd</span>
          <span className="activity-action">
            {item.action === 'created' ? 'Created' : item.action} {item.type}:
          </span>
          <span className="activity-target">{item.name}</span>
          <span className="activity-time">Past Hour</span>
        </div>
      )) : (
        <div className="activity-item empty">
          <span>No recent activity</span>
        </div>
      )}
    </div>
  </div>
);

// ============== DATABASE STATUS ==============
const DatabaseStatus = ({ connected }) => {
  const chartData = [40, 55, 45, 60, 50, 65, 55, 70, 60, 75, 65, 70];
  
  return (
    <div className="cyber-card db-status-card" data-testid="db-status-card">
      <div className="cyber-card-header">
        <h3><Database size={16} /> Database Status</h3>
      </div>
      <div className="db-chart">
        <div className="chart-label">Reads /24 hours</div>
        <svg className="chart-svg" viewBox="0 0 300 80">
          <defs>
            <linearGradient id="chartGradient" x1="0%" y1="0%" x2="0%" y2="100%">
              <stop offset="0%" stopColor="#00E0C6" stopOpacity="0.3"/>
              <stop offset="100%" stopColor="#00E0C6" stopOpacity="0"/>
            </linearGradient>
          </defs>
          <path 
            d={`M 0,${80 - chartData[0]} ${chartData.map((v, i) => `L ${i * 27},${80 - v}`).join(' ')} L 300,${80 - chartData[11]} L 300,80 L 0,80 Z`}
            fill="url(#chartGradient)"
          />
          <path 
            d={`M 0,${80 - chartData[0]} ${chartData.map((v, i) => `L ${i * 27},${80 - v}`).join(' ')}`}
            fill="none"
            stroke="#00E0C6"
            strokeWidth="2"
          />
          {chartData.map((v, i) => (
            <circle key={i} cx={i * 27} cy={80 - v} r="3" fill="#00E0C6" />
          ))}
        </svg>
        <div className="chart-labels">
          <span>BBBBS</span>
          <span>Inventrion</span>
          <span>DJ Sayd DB</span>
          <span>Spreadoools</span>
          <span>2024</span>
        </div>
      </div>
    </div>
  );
};

// ============== MINI TABLE ==============
const MiniTable = ({ title, icon: Icon, data, columns, link }) => (
  <div className="cyber-card mini-table" data-testid={`table-${title.toLowerCase()}`}>
    <div className="cyber-card-header">
      <h3><Icon size={16} /> {title}</h3>
      <button className="cyber-link">SEE MORE <ChevronRight size={14} /></button>
    </div>
    <table>
      <thead>
        <tr>
          {columns.map((col, i) => (
            <th key={i}>{col.label}</th>
          ))}
        </tr>
      </thead>
      <tbody>
        {data?.slice(0, 3).map((item, i) => (
          <tr key={i}>
            {columns.map((col, j) => (
              <td key={j}>{item[col.key] || '-'}</td>
            ))}
          </tr>
        ))}
        {(!data || data.length === 0) && (
          <tr><td colSpan={columns.length} className="empty-row">No data</td></tr>
        )}
      </tbody>
    </table>
  </div>
);

// ============== DASHBOARD ==============
const Dashboard = () => {
  const [stats, setStats] = useState(null);
  const [artists, setArtists] = useState([]);
  const [projects, setProjects] = useState([]);
  const [documents, setDocuments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [dbConnected, setDbConnected] = useState(false);

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const [statsRes, artistsRes, projectsRes, docsRes, dbRes] = await Promise.all([
        api.getDashboardStats(),
        api.getArtists(),
        api.getProjects(),
        api.getDocuments(),
        api.testDb()
      ]);
      setStats(statsRes.data);
      setArtists(artistsRes.data);
      setProjects(projectsRes.data);
      setDocuments(docsRes.data);
      setDbConnected(dbRes.data?.db_connected || false);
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
        <div className="cyber-loader"></div>
        <span>Initializing LabelOS...</span>
      </div>
    );
  }

  return (
    <div className="dashboard" data-testid="dashboard">
      <div className="page-title">
        <h1>Dashboard</h1>
      </div>

      {/* Stats Row */}
      <div className="stats-row">
        <CyberStatCard icon={Music} label="Total Artists" value={stats?.total_artists || 0} variant="cyan" />
        <CyberStatCard icon={FolderKanban} label="Total Projects" value={stats?.total_projects || 0} variant="cyan" />
        <CyberStatCard icon={Handshake} label="Total Partners" value={stats?.total_partners || 0} variant="cyan" />
        <CyberStatCard icon={FileText} label="Total Documents" value={stats?.total_documents || 0} variant="cyan" />
        <div className="cyber-stat-card status-card">
          <div className="cyber-card-inner">
            <Database size={24} />
            <div className="status-text">Database Status</div>
            <div className={`status-badge ${dbConnected ? 'online' : 'offline'}`}>
              {dbConnected ? 'Operational' : 'Offline'}
            </div>
          </div>
        </div>
      </div>

      {/* Middle Row */}
      <div className="middle-row">
        <ActivityFeed activities={stats?.recent_activity} />
        <DatabaseStatus connected={dbConnected} />
      </div>

      {/* Bottom Row - Tables */}
      <div className="bottom-row">
        <MiniTable 
          title="Artists" 
          icon={Music} 
          data={artists}
          columns={[
            { key: 'stage_name', label: 'Database' },
            { key: 'main_genre', label: 'Shortcut Chain' }
          ]}
        />
        <MiniTable 
          title="Projects" 
          icon={FolderKanban} 
          data={projects}
          columns={[
            { key: 'title', label: 'DJ Stage' },
            { key: 'status', label: 'Dimension' }
          ]}
        />
        <MiniTable 
          title="Documents" 
          icon={FileText} 
          data={documents}
          columns={[
            { key: 'title', label: 'Database' },
            { key: 'status', label: 'Creations' }
          ]}
        />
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
      <div className="page-title">
        <h1><Icon size={24} /> {title}</h1>
        <div className="page-actions">
          <button onClick={fetchItems} className="cyber-btn secondary" data-testid="refresh-list">
            <RefreshCw size={16} />
          </button>
          <button onClick={() => setShowForm(!showForm)} className="cyber-btn primary" data-testid="add-new">
            <Plus size={16} />
            Add {entityName.slice(0, -1)}
          </button>
        </div>
      </div>

      {showForm && (
        <div className="cyber-card create-form" data-testid="create-form">
          <h3>Create New {entityName.slice(0, -1)}</h3>
          <form onSubmit={handleCreate}>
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
              <button type="button" onClick={() => setShowForm(false)} className="cyber-btn secondary">Cancel</button>
              <button type="submit" className="cyber-btn primary" data-testid="submit-create">Create</button>
            </div>
          </form>
        </div>
      )}

      {loading ? (
        <div className="loading-container">
          <div className="cyber-loader"></div>
        </div>
      ) : (
        <div className="cyber-card data-table-card">
          <table className="data-table">
            <thead>
              <tr>
                {fields.slice(0, 4).map((field) => (
                  <th key={field.name}>{field.label}</th>
                ))}
                <th>Status</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {items.length > 0 ? items.map((item) => (
                <tr key={item.id} data-testid={`row-${item.id}`}>
                  {fields.slice(0, 4).map((field) => (
                    <td key={field.name}>{item[field.name] || '-'}</td>
                  ))}
                  <td>
                    <span className={`status-pill ${item.status}`}>{item.status || 'active'}</span>
                  </td>
                  <td>
                    <button className="action-btn"><Eye size={14} /></button>
                    <button className="action-btn"><MoreHorizontal size={14} /></button>
                  </td>
                </tr>
              )) : (
                <tr>
                  <td colSpan={6} className="empty-row">
                    <div className="empty-state">
                      <Icon size={32} />
                      <span>No {entityName} found</span>
                    </div>
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};

// ============== PAGE CONFIGS ==============
const artistFields = [
  { name: "stage_name", label: "Stage Name", required: true, placeholder: "e.g., DJ Sayd" },
  { name: "legal_name", label: "Legal Name", placeholder: "Full legal name" },
  { name: "main_genre", label: "Main Genre", placeholder: "e.g., Hip Hop / EDM" },
  { name: "country", label: "Country", placeholder: "e.g., France" },
  { name: "email", label: "Email", type: "email", placeholder: "artist@email.com" },
  { name: "status", label: "Status", placeholder: "active / inactive" },
];

const projectFields = [
  { name: "title", label: "Title", required: true, placeholder: "Project title" },
  { name: "type", label: "Type", placeholder: "album / single / tour" },
  { name: "status", label: "Status", placeholder: "planning / production" },
  { name: "description", label: "Description", placeholder: "Project description" },
];

const partnerFields = [
  { name: "name", label: "Name", required: true, placeholder: "Partner name" },
  { name: "type", label: "Type", placeholder: "media / sponsor" },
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
        <div className="main-wrapper">
          <Header />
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
      </div>
    </BrowserRouter>
  );
}

export default App;
