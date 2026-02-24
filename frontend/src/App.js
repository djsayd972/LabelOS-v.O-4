import { useState, useEffect, useCallback } from "react";
import "@/App.css";
import "@/components/SaaS.css";
import "@/components/SaaSEnhanced.css";
import "@/components/Onboarding.css";
import "@/components/ArtistStyles.css";
import "@/components/LegalVault.css";
import "@/components/DSPOps.css";
import "@/components/PMSDashboard.css";
import "@/components/TeamMatrix.css";
import "@/components/LanguageSwitcher.css";
import "@/components/WorkspaceMembers.css";
import "@/components/ActivateAccount.css";
import { BrowserRouter, Routes, Route, NavLink, useLocation, useNavigate, useParams, Link } from "react-router-dom";
import axios from "axios";
import { 
  Music, Users, FolderKanban, Handshake, FileText, 
  LayoutDashboard, Plus, RefreshCw, ChevronRight, ChevronDown,
  Activity, Clock, Database, Search, Bell, Settings,
  Home, TrendingUp, Eye, Edit, Trash2, X, ArrowLeft, LogOut, CreditCard, Shield, UserPlus, Vault, Package, ListTodo, Network, Globe,
  Target, Brain
} from "lucide-react";

// SaaS Components (Additive)
import { AuthProvider, useAuth, ProtectedRoute, LoginPage, RegisterPage, ForgotPasswordPage, ResetPasswordPage } from "@/components/Auth";
import { WebSocketProvider, useWebSocket } from "@/components/WebSocketContext";
import { RealtimeIndicator } from "@/components/RealtimeIndicator";
import { BillingPage, BillingSuccessPage, PaywallOverlay, useSubscription } from "@/components/Billing";
import { TermsPage, PrivacyPage, CookiesPage, CookieBanner } from "@/components/Legal";
import { SettingsPageEnhanced } from "@/components/SettingsEnhanced";
import { AdminDashboard, AdminTenantsList, AdminUsersList } from "@/components/AdminPanel";
import { OnboardingWizard } from "@/components/Onboarding";
import { ArtistDashboard } from "@/components/ArtistDashboard";
import { InviteAcceptPage } from "@/components/InviteAccept";
import { LegalVaultPage } from "@/components/LegalVault";
import { DSPOpsPage } from "@/components/DSPOps";
import { PMSDashboardPage } from "@/components/PMSDashboard";
import { TeamMatrixPage } from "@/components/TeamMatrix";
import { LanguageSwitcherCompact } from "@/components/LanguageSwitcher";
import { I18nProvider, useI18n } from "@/i18n";
import { WorkspaceMembersPage } from "@/components/WorkspaceMembers";
import { ActivateAccountPage } from "@/components/ActivateAccount";
import { WorkspaceModeProvider, useWorkspaceMode, HideIfInternal } from "@/components/WorkspaceMode";
import { UnassignedUserScreen } from "@/components/UnassignedUser";
import { EnterpriseAdminPanel } from "@/components/EnterpriseAdminPanel";
import "@/components/UnassignedUser.css";
import "@/components/EnterpriseAdminPanel.css";

// V3 Entry System Components
import { EntryScreen, PendingRequestInbox, WelcomeHubPage, JoinPage, MyRequestsPage, AdminApprovalsPage, DemoTunnel } from "@/components/entry";
import "@/components/entry/EntryScreen.css";
import "@/components/entry/PendingRequestInbox.css";
import "@/components/entry/WelcomeHub.css";
import "@/components/entry/JoinPage.css";
import "@/components/entry/MyRequestsPage.css";
import "@/components/entry/AdminApprovalsPage.css";
import "@/components/entry/DemoTunnel.css";

// P0 Pages - Planning & Finance
import { PlanningPage } from "@/pages/PlanningPage";
import "@/pages/PlanningPage.css";
import { FinanceBudgetsPage } from "@/pages/FinanceBudgetsPage";
import "@/pages/FinanceBudgetsPage.css";

// P0 Pages - Billing & Subscription (Refactored TICKET 2)
import { PricingPage, CreateWorkspacePage } from "@/pages/billing";

// Legacy CSS (to be removed after full refactor)
import "@/pages/PricingPage.css";
import "@/pages/CreateWorkspacePage.css";

// TICKET 2 - Refactored Pages with UI Kit
import { 
  LoginPage as RefactoredLoginPage,
  RegisterPage as RefactoredRegisterPage,
  ForgotPasswordPage as RefactoredForgotPasswordPage,
  ResetPasswordPage as RefactoredResetPasswordPage
} from "@/pages/auth";
import { DashboardHome } from "@/pages/dashboard";
import { ArtistsPage as RefactoredArtistsPage } from "@/pages/artists";
import { ProjectsPage as RefactoredProjectsPage } from "@/pages/projects";
import { FinanceCockpit } from "@/pages/finance";
import { LegalCockpit } from "@/pages/legal";
import { AdminLCXExports } from "@/pages/admin";
import { CommFeed } from "@/pages/communication";

// AI Cockpit - Intelligence Center
import AICockpit from "@/pages/ai-cockpit/AICockpit";
import "@/pages/ai-cockpit/AICockpit.css";

// Executive Dashboard - Strategic Control
import ExecutiveDashboard from "@/pages/executive/ExecutiveDashboard";
import "@/pages/executive/ExecutiveDashboard.css";

// V3 Role Cockpits
import { CockpitRouter } from "@/components/cockpits";
import "@/components/cockpits/CockpitStyles.css";

// AI Chat Assistant
import { GlobalAIChat } from "@/components/ai";
import "@/components/ai/AIChatAssistant.css";

// LCX Certified Export (legacy - keep for backward compat)
import { CertifiedExport } from "@/components/admin/CertifiedExport";
import "@/components/admin/CertifiedExport.css";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

// ============== API HELPERS ==============
const api = {
  getDashboardStats: () => axios.get(`${API}/dashboard/stats`),
  getArtists: () => axios.get(`${API}/artists`),
  getArtist: (id) => axios.get(`${API}/artists/${id}`),
  createArtist: (data) => axios.post(`${API}/artists`, data),
  updateArtist: (id, data) => axios.patch(`${API}/artists/${id}`, data),
  deleteArtist: (id) => axios.delete(`${API}/artists/${id}`),
  getProjects: () => axios.get(`${API}/projects`),
  getProject: (id) => axios.get(`${API}/projects/${id}`),
  createProject: (data) => axios.post(`${API}/projects`, data),
  updateProject: (id, data) => axios.patch(`${API}/projects/${id}`, data),
  deleteProject: (id) => axios.delete(`${API}/projects/${id}`),
  getPartners: () => axios.get(`${API}/partners`),
  createPartner: (data) => axios.post(`${API}/partners`, data),
  getDocuments: () => axios.get(`${API}/documents`),
  createDocument: (data) => axios.post(`${API}/documents`, data),
  testDb: () => axios.get(`${API}/db/test`),
};

// ============== HEADER WITH NAVIGATION ==============
const Header = () => {
  const navigate = useNavigate();
  const [searchQuery, setSearchQuery] = useState("");
  const { user, logout, isAuthenticated } = useAuth();
  const { t } = useI18n();
  const { isConnected, connectionState, ConnectionState } = useWebSocket();

  const handleSearch = (e) => {
    e.preventDefault();
    if (searchQuery.trim()) {
      navigate(`/search?q=${encodeURIComponent(searchQuery.trim())}`);
    }
  };

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const getUserInitials = () => {
    if (user?.name) {
      return user.name.split(' ').map(n => n[0]).join('').toUpperCase().slice(0, 2);
    }
    return 'U';
  };

  const getRealtimeStatus = () => {
    switch (connectionState) {
      case ConnectionState.CONNECTED:
        return { color: '#10b981', text: 'Temps réel' };
      case ConnectionState.CONNECTING:
      case ConnectionState.RECONNECTING:
        return { color: '#f59e0b', text: 'Connexion...' };
      default:
        return { color: '#6b7280', text: 'Hors ligne' };
    }
  };

  const rtStatus = getRealtimeStatus();

  return (
    <header className="main-header" data-testid="header">
      <form onSubmit={handleSearch} className="search-container">
        <Search size={18} className="search-icon" />
        <input 
          type="text" 
          placeholder={t('common.search')} 
          className="search-input" 
          data-testid="search-input"
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
        />
      </form>
      <div className="header-right">
        <div className="db-indicator" data-testid="db-indicator">
          <span className="db-dot"></span>
          <span>Database Online</span>
        </div>
        {isAuthenticated && (
          <div className="realtime-status" data-testid="realtime-status" title={rtStatus.text}>
            <span className="realtime-dot" style={{ backgroundColor: rtStatus.color }}></span>
            <span style={{ color: rtStatus.color }}>{rtStatus.text}</span>
          </div>
        )}
        <LanguageSwitcherCompact />
        <button className="header-btn" onClick={() => navigate('/billing')} data-testid="billing-btn" title={t('nav.billing')}>
          <CreditCard size={18} />
        </button>
        <button className="header-btn" onClick={() => navigate('/settings')} data-testid="settings-btn" title={t('nav.settings')}>
          <Settings size={18} />
        </button>
        {isAuthenticated && (
          <button className="header-btn" onClick={handleLogout} data-testid="logout-btn" title={t('nav.logout')}>
            <LogOut size={18} />
          </button>
        )}
        {/* Real-time status indicator */}
        <RealtimeIndicator compact />
        <div 
          className="user-profile" 
          data-testid="user-profile"
          onClick={() => navigate('/profile')}
          role="button"
          tabIndex={0}
        >
          <div className="user-avatar">
            <span>{getUserInitials()}</span>
          </div>
          <span className="user-name">{user?.name || 'User'}</span>
          <ChevronDown size={16} />
        </div>
      </div>
    </header>
  );
};

// ============== SIDEBAR WITH NAVLINK ==============
const Sidebar = () => {
  const { user, token } = useAuth();
  const { t } = useI18n();
  const [pendingCount, setPendingCount] = useState(0);
  
  const isSuperAdmin = user?.role === 'super_admin';
  const isAdmin = user?.system_role === 'SYSTEM_ADMIN' || user?.system_role === 'LABEL_ADMIN' || 
                  user?.role === 'admin' || user?.role === 'super_admin';
  const canAccessVault = ['admin', 'super_admin', 'manager', 'viewer'].includes(user?.role);
  const canAccessDSPOps = ['admin', 'super_admin', 'manager', 'viewer'].includes(user?.role);
  const canAccessPMS = ['admin', 'super_admin', 'manager', 'viewer', 'artist'].includes(user?.role);
  
  // Strategic roles - can access Executive Dashboard (decision makers)
  const STRATEGIC_ROLES = ['SYSTEM_ADMIN', 'LABEL_ADMIN', 'OPS_MANAGER', 'FINANCE_RESTRICT'];
  const canAccessExecutive = STRATEGIC_ROLES.includes(user?.system_role) || 
                             ['admin', 'super_admin', 'manager'].includes(user?.role);
  
  // Internal team - can access AI Center (all except external roles)
  const EXTERNAL_ROLES = ['ARTIST_USER', 'PARTNER_VIEW'];
  const canAccessAI = !EXTERNAL_ROLES.includes(user?.system_role) && user?.role !== 'artist';
  
  // Fetch pending approvals count for admins
  useEffect(() => {
    let isMounted = true;
    let intervalId;
    
    const fetchPendingCount = async () => {
      if (!isAdmin || !token) return;
      try {
        const res = await fetch(`${API}/entry/admin/pending-count`, {
          headers: { 'Authorization': `Bearer ${token}` }
        });
        if (res.ok && isMounted) {
          const data = await res.json();
          setPendingCount(data.count || 0);
        }
      } catch (err) {
        if (isMounted) console.error('Failed to fetch pending count:', err);
      }
    };
    
    fetchPendingCount();
    // Refresh every 60 seconds
    intervalId = setInterval(() => {
      if (isMounted) fetchPendingCount();
    }, 60000);
    
    return () => {
      isMounted = false;
      if (intervalId) clearInterval(intervalId);
    };
  }, [isAdmin, token]);
  
  const navItems = [
    { path: "/", icon: Home, labelKey: "nav.dashboard", end: true },
    { path: "/artists", icon: Music, labelKey: "nav.artists" },
    { path: "/projects", icon: FolderKanban, labelKey: "nav.projects" },
    { path: "/partners", icon: Handshake, labelKey: "nav.partners" },
    { path: "/documents", icon: FileText, labelKey: "nav.documents" },
  ];

  return (
    <aside className="sidebar" data-testid="sidebar">
      <div className="sidebar-header">
        <Link to="/" className="logo-container" data-testid="logo-link">
          <img src="/labelos-logo.png" alt="LabelOS" className="logo-image" />
          <span className="logo-text">LABEL OS</span>
        </Link>
      </div>
      <nav className="sidebar-nav">
        {/* === SECTION: Gestion Quotidienne === */}
        {navItems.map((item) => (
          <NavLink
            key={item.path}
            to={item.path}
            end={item.end}
            className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}
            data-testid={`nav-${item.labelKey.split('.')[1]}`}
          >
            <item.icon size={18} />
            <span>{t(item.labelKey)}</span>
          </NavLink>
        ))}
        
        {/* === SECTION SEPARATOR: Opérations === */}
        {(canAccessPMS || canAccessDSPOps || canAccessVault) && (
          <div className="nav-section-label">Opérations</div>
        )}
        
        {/* PMS Dashboard - All roles */}
        {canAccessPMS && (
          <NavLink
            to="/pms"
            className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}
            data-testid="nav-pms"
          >
            <ListTodo size={18} />
            <span>{t('nav.pms')}</span>
          </NavLink>
        )}
        
        {/* DSP Ops - Role-based access */}
        {canAccessDSPOps && (
          <NavLink
            to="/dsp-ops"
            className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}
            data-testid="nav-dsp-ops"
          >
            <Package size={18} />
            <span>{t('nav.dspOps')}</span>
          </NavLink>
        )}
        
        {/* Legal Vault - Role-based access */}
        {canAccessVault && (
          <NavLink
            to="/legal-vault"
            className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}
            data-testid="nav-legal-vault"
          >
            <Vault size={18} />
            <span>{t('nav.legalVault')}</span>
          </NavLink>
        )}
        
        {/* Team Matrix - Admin only */}
        {canAccessVault && (
          <NavLink
            to="/team-matrix"
            className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}
            data-testid="nav-team-matrix"
          >
            <Network size={18} />
            <span>{t('nav.teamMatrix')}</span>
          </NavLink>
        )}
        
        {/* P0: Admin Approvals - Admin only */}
        {isAdmin && (
          <NavLink
            to="/admin/approvals"
            className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}
            data-testid="nav-approvals"
          >
            <UserPlus size={18} />
            <span>Approbations</span>
            {pendingCount > 0 && (
              <span className="nav-badge">{pendingCount}</span>
            )}
          </NavLink>
        )}
        
        {/* === SECTION SEPARATOR: Intelligence === */}
        {(canAccessExecutive || canAccessAI) && (
          <div className="nav-section-label">Intelligence</div>
        )}
        
        {/* Executive Dashboard - Strategic decision makers */}
        {canAccessExecutive && (
          <NavLink
            to="/executive"
            className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}
            data-testid="nav-executive"
          >
            <Target size={18} />
            <span>Stratégie & Risques</span>
          </NavLink>
        )}
        
        {/* AI Center - Internal team */}
        {canAccessAI && (
          <NavLink
            to="/ai"
            className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}
            data-testid="nav-ai-center"
          >
            <Brain size={18} />
            <span>Assistant IA</span>
          </NavLink>
        )}
        
        {/* Admin Panel - Super Admin Only */}
        {isSuperAdmin && (
          <NavLink
            to="/admin"
            className={({ isActive }) => `nav-item admin-nav ${isActive ? "active" : ""}`}
            data-testid="nav-admin"
          >
            <Shield size={18} />
            <span>{t('nav.adminPanel')}</span>
          </NavLink>
        )}
      </nav>
      <div className="sidebar-decoration">
        <div className="cube-decoration"></div>
      </div>
    </aside>
  );
};

// ============== ARTIST SIDEBAR (Simplified) ==============
const ArtistSidebar = () => {
  const navItems = [
    { path: "/", icon: Home, label: "Dashboard", end: true },
    { path: "/projects", icon: FolderKanban, label: "My Projects" },
  ];

  return (
    <aside className="sidebar artist-sidebar" data-testid="artist-sidebar">
      <div className="sidebar-header">
        <Link to="/" className="logo-container" data-testid="logo-link">
          <img src="/labelos-logo.png" alt="LabelOS" className="logo-image" />
          <span className="logo-text">LABEL OS</span>
        </Link>
      </div>
      <nav className="sidebar-nav">
        {navItems.map((item) => (
          <NavLink
            key={item.path}
            to={item.path}
            end={item.end}
            className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}
            data-testid={`nav-${item.label.toLowerCase().replace(' ', '-')}`}
          >
            <item.icon size={18} />
            <span>{item.label}</span>
          </NavLink>
        ))}
        {/* Artists can access Legal Vault to see their own documents */}
        <NavLink
          to="/legal-vault"
          className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}
          data-testid="nav-legal-vault"
        >
          <Vault size={18} />
          <span>My Documents</span>
        </NavLink>
      </nav>
      <div className="sidebar-decoration">
        <div className="cube-decoration"></div>
      </div>
    </aside>
  );
};

// ============== CLICKABLE CYBER STAT CARD ==============
const CyberStatCard = ({ icon: Icon, label, value, variant = "default", to }) => {
  const navigate = useNavigate();
  
  const handleClick = () => {
    if (to) {
      navigate(to);
    }
  };

  return (
    <div 
      className={`cyber-stat-card ${variant} ${to ? 'clickable' : ''}`} 
      data-testid={`stat-${label.toLowerCase().replace(/\s/g, '-')}`}
      onClick={handleClick}
      role={to ? "button" : undefined}
      tabIndex={to ? 0 : undefined}
    >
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
};

// ============== ACTIVITY FEED WITH NAVIGATION ==============
const ActivityFeed = ({ activities }) => {
  const navigate = useNavigate();

  const getActivityLink = (item) => {
    if (item.type === 'artist') return '/artists';
    if (item.type === 'project') return '/projects';
    if (item.type === 'partner') return '/partners';
    if (item.type === 'document') return '/documents';
    return '/';
  };

  return (
    <div className="cyber-card activity-feed" data-testid="activity-feed">
      <div className="cyber-card-header">
        <h3><Clock size={16} /> Recent Activity</h3>
        <Link to="/activity" className="cyber-link" data-testid="see-earlier-link">
          SEE EARLIER <ChevronRight size={14} />
        </Link>
      </div>
      <div className="activity-list">
        {activities?.length > 0 ? activities.map((item, i) => (
          <div 
            key={i} 
            className="activity-item clickable"
            onClick={() => navigate(getActivityLink(item))}
            role="button"
            tabIndex={0}
            data-testid={`activity-item-${i}`}
          >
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
};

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

// ============== MINI TABLE WITH NAVIGATION ==============
const MiniTable = ({ title, icon: Icon, data, columns, linkTo }) => {
  const navigate = useNavigate();

  return (
    <div className="cyber-card mini-table" data-testid={`table-${title.toLowerCase()}`}>
      <div className="cyber-card-header">
        <h3><Icon size={16} /> {title}</h3>
        <Link to={linkTo} className="cyber-link" data-testid={`see-more-${title.toLowerCase()}`}>
          SEE MORE <ChevronRight size={14} />
        </Link>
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
            <tr 
              key={i} 
              className="clickable-row"
              onClick={() => navigate(`${linkTo}/${item.id}`)}
              data-testid={`mini-row-${item.id}`}
            >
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
};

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

      {/* Stats Row - All Clickable */}
      <div className="stats-row">
        <CyberStatCard icon={Music} label="Total Artists" value={stats?.total_artists || 0} variant="cyan" to="/artists" />
        <CyberStatCard icon={FolderKanban} label="Total Projects" value={stats?.total_projects || 0} variant="cyan" to="/projects" />
        <CyberStatCard icon={Handshake} label="Total Partners" value={stats?.total_partners || 0} variant="cyan" to="/partners" />
        <CyberStatCard icon={FileText} label="Total Documents" value={stats?.total_documents || 0} variant="cyan" to="/documents" />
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

      {/* Bottom Row - Tables with Navigation */}
      <div className="bottom-row">
        <MiniTable 
          title="Artists" 
          icon={Music} 
          data={artists}
          columns={[
            { key: 'stage_name', label: 'Name' },
            { key: 'main_genre', label: 'Genre' }
          ]}
          linkTo="/artists"
        />
        <MiniTable 
          title="Projects" 
          icon={FolderKanban} 
          data={projects}
          columns={[
            { key: 'title', label: 'Titre' },
            { key: 'status', label: 'Statut' }
          ]}
          linkTo="/projects"
        />
        <MiniTable 
          title="Documents" 
          icon={FileText} 
          data={documents}
          columns={[
            { key: 'title', label: 'Titre' },
            { key: 'status', label: 'Statut' }
          ]}
          linkTo="/documents"
        />
      </div>
    </div>
  );
};

// ============== LIST PAGE WITH FULL ROUTING ==============
const ListPage = ({ title, icon: Icon, fetchFn, createFn, deleteFn, fields, entityName, basePath }) => {
  const navigate = useNavigate();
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

  const handleDelete = async (id) => {
    if (window.confirm(`Delete this ${entityName.slice(0, -1)}?`)) {
      try {
        await deleteFn(id);
        fetchItems();
      } catch (err) {
        console.error(`Failed to delete:`, err);
      }
    }
  };

  const handleAddNew = () => {
    navigate(`${basePath}/new`);
  };

  const handleView = (id) => {
    navigate(`${basePath}/${id}`);
  };

  const handleEdit = (id) => {
    navigate(`${basePath}/${id}/edit`);
  };

  return (
    <div className="list-page" data-testid={`${entityName}-page`}>
      <div className="page-title">
        <h1><Icon size={24} /> {title}</h1>
        <div className="page-actions">
          <button onClick={fetchItems} className="cyber-btn secondary" data-testid="refresh-list">
            <RefreshCw size={16} />
          </button>
          <button onClick={handleAddNew} className="cyber-btn primary" data-testid="add-new">
            <Plus size={16} />
            Add {entityName.slice(0, -1)}
          </button>
        </div>
      </div>

      {showForm && (
        <div className="cyber-card create-form" data-testid="create-form">
          <div className="form-header">
            <h3>Create New {entityName.slice(0, -1)}</h3>
            <button onClick={() => setShowForm(false)} className="close-btn" data-testid="close-form">
              <X size={18} />
            </button>
          </div>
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
                {/* Only add Status column if not already in first 4 fields */}
                {!fields.slice(0, 4).some(f => f.name === 'status') && (
                  <th>Statut</th>
                )}
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {items.length > 0 ? items.map((item) => (
                <tr key={item.id} data-testid={`row-${item.id}`}>
                  {fields.slice(0, 4).map((field) => (
                    <td key={field.name}>
                      <span 
                        className="cell-link" 
                        onClick={() => handleView(item.id)}
                        role="button"
                        tabIndex={0}
                      >
                        {field.name === 'status' ? (
                          <span className={`status-pill ${item[field.name]}`}>{item[field.name] || 'active'}</span>
                        ) : (
                          item[field.name] || '-'
                        )}
                      </span>
                    </td>
                  ))}
                  {/* Only add Status cell if not already in first 4 fields */}
                  {!fields.slice(0, 4).some(f => f.name === 'status') && (
                    <td>
                      <span className={`status-pill ${item.status}`}>{item.status || 'active'}</span>
                    </td>
                  )}
                  <td className="actions-cell">
                    <button 
                      className="action-btn" 
                      onClick={() => handleView(item.id)}
                      title="Voir les détails"
                      data-testid={`view-${item.id}`}
                    >
                      <Eye size={14} />
                    </button>
                    <button 
                      className="action-btn" 
                      onClick={() => handleEdit(item.id)}
                      title="Modifier"
                      data-testid={`edit-${item.id}`}
                    >
                      <Edit size={14} />
                    </button>
                    <button 
                      className="action-btn danger" 
                      onClick={() => handleDelete(item.id)}
                      title="Supprimer"
                      data-testid={`delete-${item.id}`}
                    >
                      <Trash2 size={14} />
                    </button>
                  </td>
                </tr>
              )) : (
                <tr>
                  <td colSpan={6} className="empty-row">
                    <div className="empty-state">
                      <Icon size={32} />
                      <span>Aucun élément trouvé</span>
                      <button onClick={handleAddNew} className="cyber-btn primary small">
                        <Plus size={14} /> Ajouter
                      </button>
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

// ============== CREATE/EDIT PAGE ==============
const CreateEditPage = ({ title, icon: Icon, fields, entityName, basePath, createFn, fetchFn, updateFn }) => {
  const navigate = useNavigate();
  const { id } = useParams();
  const isEdit = id && id !== 'new';
  const [formData, setFormData] = useState({});
  const [loading, setLoading] = useState(isEdit);

  useEffect(() => {
    if (isEdit && fetchFn) {
      fetchFn(id).then(res => {
        setFormData(res.data);
        setLoading(false);
      }).catch(err => {
        console.error('Failed to fetch item:', err);
        setLoading(false);
      });
    }
  }, [id, isEdit, fetchFn]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      if (isEdit && updateFn) {
        await updateFn(id, formData);
      } else {
        await createFn(formData);
      }
      navigate(basePath);
    } catch (err) {
      console.error('Failed to save:', err);
    }
  };

  if (loading) {
    return (
      <div className="loading-container">
        <div className="cyber-loader"></div>
      </div>
    );
  }

  return (
    <div className="create-edit-page" data-testid={`${entityName}-form-page`}>
      <div className="page-title">
        <button onClick={() => navigate(basePath)} className="back-btn" data-testid="back-btn">
          <ArrowLeft size={18} />
        </button>
        <h1><Icon size={24} /> {isEdit ? `Edit ${entityName.slice(0, -1)}` : `New ${entityName.slice(0, -1)}`}</h1>
      </div>

      <div className="cyber-card create-form">
        <form onSubmit={handleSubmit}>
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
            <button type="button" onClick={() => navigate(basePath)} className="cyber-btn secondary">Cancel</button>
            <button type="submit" className="cyber-btn primary" data-testid="submit-form">
              {isEdit ? 'Update' : 'Create'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

// ============== DETAIL VIEW PAGE ==============
const DetailPage = ({ title, icon: Icon, fields, entityName, basePath, fetchFn, deleteFn }) => {
  const navigate = useNavigate();
  const { id } = useParams();
  const [item, setItem] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (fetchFn && id) {
      fetchFn(id).then(res => {
        setItem(res.data);
        setLoading(false);
      }).catch(err => {
        console.error('Failed to fetch item:', err);
        navigate(basePath);
      });
    }
  }, [id, fetchFn, navigate, basePath]);

  const handleDelete = async () => {
    if (window.confirm(`Delete this ${entityName.slice(0, -1)}?`)) {
      try {
        await deleteFn(id);
        navigate(basePath);
      } catch (err) {
        console.error('Failed to delete:', err);
      }
    }
  };

  if (loading) {
    return (
      <div className="loading-container">
        <div className="cyber-loader"></div>
      </div>
    );
  }

  return (
    <div className="detail-page" data-testid={`${entityName}-detail-page`}>
      <div className="page-title">
        <button onClick={() => navigate(basePath)} className="back-btn" data-testid="back-btn">
          <ArrowLeft size={18} />
        </button>
        <h1><Icon size={24} /> {item?.[fields[0].name] || title}</h1>
        <div className="page-actions">
          <button onClick={() => navigate(`${basePath}/${id}/edit`)} className="cyber-btn secondary" data-testid="edit-btn">
            <Edit size={16} /> Edit
          </button>
          <button onClick={handleDelete} className="cyber-btn danger" data-testid="delete-btn">
            <Trash2 size={16} /> Delete
          </button>
        </div>
      </div>

      <div className="cyber-card detail-card">
        <div className="detail-grid">
          {fields.map((field) => (
            <div key={field.name} className="detail-item">
              <span className="detail-label">{field.label}</span>
              <span className="detail-value">{item?.[field.name] || '-'}</span>
            </div>
          ))}
          <div className="detail-item">
            <span className="detail-label">Status</span>
            <span className={`status-pill ${item?.status}`}>{item?.status || 'active'}</span>
          </div>
          <div className="detail-item">
            <span className="detail-label">Created</span>
            <span className="detail-value">{item?.created_at ? new Date(item.created_at).toLocaleString() : '-'}</span>
          </div>
        </div>
      </div>
    </div>
  );
};

// ============== SEARCH PAGE ==============
const SearchPage = () => {
  const location = useLocation();
  const navigate = useNavigate();
  const searchParams = new URLSearchParams(location.search);
  const query = searchParams.get('q') || '';

  return (
    <div className="search-page" data-testid="search-page">
      <div className="page-title">
        <h1><Search size={24} /> Search Results</h1>
      </div>
      <div className="cyber-card">
        <p>Searching for: <strong>"{query}"</strong></p>
        <p className="search-hint">Search functionality coming soon. Navigate to specific modules:</p>
        <div className="quick-links">
          <Link to="/artists" className="cyber-btn secondary"><Music size={16} /> Artists</Link>
          <Link to="/projects" className="cyber-btn secondary"><FolderKanban size={16} /> Projects</Link>
          <Link to="/partners" className="cyber-btn secondary"><Handshake size={16} /> Partners</Link>
          <Link to="/documents" className="cyber-btn secondary"><FileText size={16} /> Documents</Link>
        </div>
      </div>
    </div>
  );
};

// ============== SETTINGS PAGE ==============
const SettingsPage = () => {
  const navigate = useNavigate();
  
  return (
    <div className="settings-page" data-testid="settings-page">
      <div className="page-title">
        <h1><Settings size={24} /> Settings</h1>
      </div>
      <div className="cyber-card">
        <h3>System Settings</h3>
        <p>LabelOS v1.0.0</p>
        <p>Configuration options coming soon.</p>
        <button onClick={() => navigate('/')} className="cyber-btn secondary">
          <ArrowLeft size={16} /> Back to Dashboard
        </button>
      </div>
    </div>
  );
};

// ============== PROFILE PAGE ==============
const ProfilePage = () => {
  const navigate = useNavigate();
  
  return (
    <div className="profile-page" data-testid="profile-page">
      <div className="page-title">
        <h1><Users size={24} /> Profile</h1>
      </div>
      <div className="cyber-card">
        <div className="profile-header">
          <div className="user-avatar large">
            <span>DS</span>
          </div>
          <div className="profile-info">
            <h2>DJ Sayd</h2>
            <p>Administrator</p>
          </div>
        </div>
        <button onClick={() => navigate('/')} className="cyber-btn secondary">
          <ArrowLeft size={16} /> Back to Dashboard
        </button>
      </div>
    </div>
  );
};

// ============== 404 PAGE ==============
const NotFoundPage = () => {
  const navigate = useNavigate();
  
  return (
    <div className="not-found-page" data-testid="not-found-page">
      <div className="cyber-card centered">
        <h1>404</h1>
        <p>Page not found</p>
        <button onClick={() => navigate('/')} className="cyber-btn primary">
          <Home size={16} /> Go to Dashboard
        </button>
      </div>
    </div>
  );
};

// ============== PAGE CONFIGS ==============
const artistFields = [
  { name: "stage_name", label: "Nom de scène", required: true, placeholder: "ex: DJ Sayd" },
  { name: "legal_name", label: "Nom légal", placeholder: "Nom complet légal" },
  { name: "main_genre", label: "Genre principal", placeholder: "ex: Hip Hop / EDM" },
  { name: "country", label: "Pays", placeholder: "ex: France" },
  { name: "email", label: "Email", type: "email", placeholder: "artiste@email.com" },
  { name: "status", label: "Statut", placeholder: "actif / inactif" },
];

const projectFields = [
  { name: "title", label: "Titre", required: true, placeholder: "Titre du projet" },
  { name: "type", label: "Type", placeholder: "album / single / tournée" },
  { name: "status", label: "Statut", placeholder: "planification / production" },
  { name: "description", label: "Description", placeholder: "Description du projet" },
];

const partnerFields = [
  { name: "name", label: "Nom", required: true, placeholder: "Nom du partenaire" },
  { name: "type", label: "Type", placeholder: "média / sponsor" },
  { name: "email", label: "Email", type: "email", placeholder: "contact@partenaire.com" },
  { name: "country", label: "Pays", placeholder: "Pays" },
  { name: "status", label: "Statut", placeholder: "actif / inactif" },
];

const documentFields = [
  { name: "title", label: "Titre", required: true, placeholder: "Titre du document" },
  { name: "status", label: "Statut", placeholder: "brouillon / révision / final" },
  { name: "version", label: "Version", placeholder: "1.0" },
  { name: "description", label: "Description", placeholder: "Description du document" },
];

// ============== MAIN APP WITH ALL ROUTES ==============
function App() {
  return (
    <BrowserRouter>
      <div className="app-container">
        <Sidebar />
        <div className="main-wrapper">
          <Header />
          <main className="main-content">
            <Routes>
              {/* Dashboard */}
              <Route path="/" element={<Dashboard />} />
              
              {/* Artists Routes */}
              <Route path="/artists" element={
                <ListPage 
                  title="Artists" 
                  icon={Music} 
                  fetchFn={api.getArtists} 
                  createFn={api.createArtist} 
                  deleteFn={api.deleteArtist}
                  fields={artistFields} 
                  entityName="artists" 
                  basePath="/artists"
                />
              } />
              <Route path="/artists/new" element={
                <CreateEditPage 
                  title="New Artist" 
                  icon={Music} 
                  fields={artistFields} 
                  entityName="artists" 
                  basePath="/artists"
                  createFn={api.createArtist}
                />
              } />
              <Route path="/artists/:id" element={
                <DetailPage 
                  title="Artist" 
                  icon={Music} 
                  fields={artistFields} 
                  entityName="artists" 
                  basePath="/artists"
                  fetchFn={api.getArtist}
                  deleteFn={api.deleteArtist}
                />
              } />
              <Route path="/artists/:id/edit" element={
                <CreateEditPage 
                  title="Edit Artist" 
                  icon={Music} 
                  fields={artistFields} 
                  entityName="artists" 
                  basePath="/artists"
                  createFn={api.createArtist}
                  fetchFn={api.getArtist}
                  updateFn={api.updateArtist}
                />
              } />
              
              {/* Projects Routes */}
              <Route path="/projects" element={
                <ListPage 
                  title="Projects" 
                  icon={FolderKanban} 
                  fetchFn={api.getProjects} 
                  createFn={api.createProject} 
                  deleteFn={api.deleteProject}
                  fields={projectFields} 
                  entityName="projects" 
                  basePath="/projects"
                />
              } />
              <Route path="/projects/new" element={
                <CreateEditPage 
                  title="New Project" 
                  icon={FolderKanban} 
                  fields={projectFields} 
                  entityName="projects" 
                  basePath="/projects"
                  createFn={api.createProject}
                />
              } />
              <Route path="/projects/:id" element={
                <DetailPage 
                  title="Project" 
                  icon={FolderKanban} 
                  fields={projectFields} 
                  entityName="projects" 
                  basePath="/projects"
                  fetchFn={api.getProject}
                  deleteFn={api.deleteProject}
                />
              } />
              <Route path="/projects/:id/edit" element={
                <CreateEditPage 
                  title="Edit Project" 
                  icon={FolderKanban} 
                  fields={projectFields} 
                  entityName="projects" 
                  basePath="/projects"
                  createFn={api.createProject}
                  fetchFn={api.getProject}
                  updateFn={api.updateProject}
                />
              } />
              
              {/* Partners Routes */}
              <Route path="/partners" element={
                <ListPage 
                  title="Partners" 
                  icon={Handshake} 
                  fetchFn={api.getPartners} 
                  createFn={api.createPartner}
                  deleteFn={() => Promise.resolve()}
                  fields={partnerFields} 
                  entityName="partners" 
                  basePath="/partners"
                />
              } />
              <Route path="/partners/new" element={
                <CreateEditPage 
                  title="New Partner" 
                  icon={Handshake} 
                  fields={partnerFields} 
                  entityName="partners" 
                  basePath="/partners"
                  createFn={api.createPartner}
                />
              } />
              
              {/* Documents Routes */}
              <Route path="/documents" element={
                <ListPage 
                  title="Documents" 
                  icon={FileText} 
                  fetchFn={api.getDocuments} 
                  createFn={api.createDocument}
                  deleteFn={() => Promise.resolve()}
                  fields={documentFields} 
                  entityName="documents" 
                  basePath="/documents"
                />
              } />
              <Route path="/documents/new" element={
                <CreateEditPage 
                  title="New Document" 
                  icon={FileText} 
                  fields={documentFields} 
                  entityName="documents" 
                  basePath="/documents"
                  createFn={api.createDocument}
                />
              } />
              
              {/* Utility Routes */}
              <Route path="/search" element={<SearchPage />} />
              <Route path="/settings" element={<SettingsPage />} />
              <Route path="/profile" element={<ProfilePage />} />
              <Route path="/notifications" element={<SettingsPage />} />
              <Route path="/activity" element={<Dashboard />} />
              
              {/* SaaS Routes (Additive) */}
              <Route path="/billing" element={<ProtectedRoute><BillingPage /></ProtectedRoute>} />
              <Route path="/billing/success" element={<ProtectedRoute><BillingSuccessPage /></ProtectedRoute>} />
              <Route path="/terms" element={<TermsPage />} />
              <Route path="/privacy" element={<PrivacyPage />} />
              <Route path="/cookies" element={<CookiesPage />} />
              
              {/* 404 Catch All */}
              <Route path="*" element={<NotFoundPage />} />
            </Routes>
          </main>
        </div>
      </div>
    </BrowserRouter>
  );
}

// ============== APP WITH AUTH WRAPPER ==============
const AppWithAuth = () => {
  return (
    <BrowserRouter>
      <I18nProvider>
        <AuthProvider>
          <WebSocketProvider>
            <WorkspaceModeProvider>
              <AppRoutes />
              {/* Floating elements wrapped in stable container to prevent removeChild errors */}
              <div id="floating-elements" key="floating-elements">
                <CookieBanner key="cookie-banner" />
                <GlobalAIChat key="global-ai-chat" />
              </div>
            </WorkspaceModeProvider>
          </WebSocketProvider>
        </AuthProvider>
      </I18nProvider>
    </BrowserRouter>
  );
};

// ============== MAIN ROUTES COMPONENT ==============
const AppRoutes = () => {
  const { isAuthenticated, loading, user, token } = useAuth();
  const location = useLocation();
  const [userStatus, setUserStatus] = useState(null);
  const [statusLoading, setStatusLoading] = useState(false);
  
  // Public routes that don't require auth
  const publicPaths = ['/login', '/register', '/forgot-password', '/reset-password', '/terms', '/privacy', '/cookies', '/invite/accept', '/activate', '/welcome', '/join', '/demo', '/create-label', '/pricing', '/billing'];
  const isPublicPath = publicPaths.some(p => location.pathname.startsWith(p));
  
  // Routes that require auth but show simplified UI (no sidebar)
  const entryPaths = ['/requests', '/create-workspace'];
  const isEntryPath = entryPaths.some(p => location.pathname.startsWith(p));
  
  // Onboarding is a special authenticated route without sidebar
  const isOnboardingPath = location.pathname === '/onboarding';
  
  // Check if user is an artist
  const isArtist = user?.role === 'artist' || user?.user_type === 'artist';

  // Fetch user status when authenticated
  useEffect(() => {
    let isMounted = true;
    
    const fetchUserStatus = async () => {
      if (!isAuthenticated || !token) return;
      
      setStatusLoading(true);
      try {
        const res = await fetch(`${API}/enterprise/my-status`, {
          headers: { 'Authorization': `Bearer ${token}` }
        });
        if (res.ok && isMounted) {
          const data = await res.json();
          setUserStatus(data);
        }
      } catch (err) {
        if (isMounted) console.error('Failed to fetch user status:', err);
      } finally {
        if (isMounted) setStatusLoading(false);
      }
    };
    
    fetchUserStatus();
    
    return () => {
      isMounted = false;
    };
  }, [isAuthenticated, token]);

  if (loading || statusLoading) {
    return (
      <div className="auth-loading">
        <div className="cyber-loader"></div>
        <span>Loading LabelOS...</span>
      </div>
    );
  }

  // Show public routes (including invite accept and activate)
  if (isPublicPath) {
    return (
      <Routes>
        {/* P0 Entry System Routes */}
        <Route path="/welcome" element={<WelcomeHubPage />} />
        <Route path="/join" element={<JoinPage />} />
        <Route path="/demo" element={<DemoTunnel />} />
        <Route path="/create-label" element={<EntryScreen />} />
        <Route path="/pricing" element={<PricingPage />} />
        
        {/* Auth Routes */}
        <Route path="/login" element={<RefactoredLoginPage />} />
        <Route path="/register" element={<RefactoredRegisterPage />} />
        <Route path="/forgot-password" element={<RefactoredForgotPasswordPage />} />
        <Route path="/reset-password" element={<RefactoredResetPasswordPage />} />
        <Route path="/invite/accept" element={<InviteAcceptPage />} />
        <Route path="/activate" element={<ActivateAccountPage />} />
        
        {/* Legal Routes */}
        <Route path="/terms" element={<TermsPage />} />
        <Route path="/privacy" element={<PrivacyPage />} />
        <Route path="/cookies" element={<CookiesPage />} />
        <Route path="*" element={<RefactoredLoginPage />} />
      </Routes>
    );
  }

  // Redirect to welcome if not authenticated (P0: /welcome is the new entry point)
  if (!isAuthenticated) {
    return (
      <Routes>
        {/* P0: Welcome is the main entry point */}
        <Route path="/welcome" element={<WelcomeHubPage />} />
        <Route path="/join" element={<JoinPage />} />
        <Route path="/demo" element={<DemoTunnel />} />
        <Route path="/create-label" element={<EntryScreen />} />
        <Route path="/pricing" element={<PricingPage />} />
        
        {/* Auth Routes */}
        <Route path="/login" element={<RefactoredLoginPage />} />
        <Route path="/register" element={<RefactoredRegisterPage />} />
        <Route path="/forgot-password" element={<RefactoredForgotPasswordPage />} />
        <Route path="/reset-password" element={<RefactoredResetPasswordPage />} />
        <Route path="/invite/accept" element={<InviteAcceptPage />} />
        <Route path="/activate" element={<ActivateAccountPage />} />
        
        {/* Legal */}
        <Route path="/terms" element={<TermsPage />} />
        <Route path="/privacy" element={<PrivacyPage />} />
        <Route path="/cookies" element={<CookiesPage />} />
        
        {/* Default: redirect to /welcome instead of /login */}
        <Route path="*" element={<WelcomeHubPage />} />
      </Routes>
    );
  }
  
  // Routes requiring authentication but no workspace yet (pricing, create-workspace)
  const needsSubscription = user?.subscription_status === 'none' || user?.needs_subscription;
  const needsWorkspace = !user?.tenant_id || user?.tenant_id === 'pending';
  
  if (needsSubscription || needsWorkspace) {
    return (
      <Routes>
        <Route path="/pricing" element={<PricingPage />} />
        <Route path="/billing/success" element={<PricingPage />} />
        <Route path="/create-workspace" element={<CreateWorkspacePage />} />
        <Route path="*" element={<PricingPage />} />
      </Routes>
    );
  }
  
  // Onboarding wizard (no sidebar/header)
  if (isOnboardingPath) {
    return (
      <Routes>
        <Route path="/onboarding" element={<OnboardingWizard />} />
      </Routes>
    );
  }

  // P0 Entry System - My Requests page (authenticated but no sidebar)
  if (isEntryPath) {
    return (
      <Routes>
        <Route path="/requests" element={<MyRequestsPage />} />
        <Route path="/create-workspace" element={<EntryScreen />} />
        <Route path="*" element={<WelcomeHubPage />} />
      </Routes>
    );
  }

  // Check if user is unassigned (no workspace) - Enterprise Access Control
  const isUnassigned = userStatus?.status === 'unassigned' && !userStatus?.has_active_workspace;
  
  if (isUnassigned) {
    return <UnassignedUserScreen userStatus={userStatus} />;
  }

  // Artist-specific dashboard (simplified UI)
  if (isArtist) {
    return (
      <div className="app-container artist-app">
        <ArtistSidebar />
        <div className="main-wrapper">
          <Header />
          <main className="main-content">
            <Routes>
              <Route path="/" element={<ArtistDashboard />} />
              <Route path="/projects/:id" element={<DetailPage title="Project" icon={FolderKanban} fetchFn={(id) => api.getProject(id)} fields={projectFields} entityName="projects" basePath="/projects" />} />
              <Route path="/legal-vault" element={<LegalVaultPage />} />
              <Route path="/pms" element={<PMSDashboardPage />} />
              <Route path="/settings" element={<SettingsPageEnhanced />} />
              <Route path="*" element={<ArtistDashboard />} />
            </Routes>
          </main>
        </div>
      </div>
    );
  }

  // Authenticated app
  return (
    <div className="app-container">
      <Sidebar />
      <div className="main-wrapper">
        <Header />
        <main className="main-content">
          <PaywallCheck />
          <Routes>
            {/* Role-based Cockpit Dashboard */}
            <Route path="/" element={<CockpitRouter />} />
            
            {/* Artists Routes */}
            <Route path="/artists" element={
              <ListPage 
                title="Artists" 
                icon={Music} 
                fetchFn={api.getArtists} 
                createFn={api.createArtist} 
                deleteFn={api.deleteArtist}
                fields={artistFields} 
                entityName="artists" 
                basePath="/artists"
              />
            } />
            <Route path="/artists/new" element={
              <CreateEditPage 
                title="New Artist" 
                icon={Music} 
                fields={artistFields} 
                entityName="artists" 
                basePath="/artists"
                createFn={api.createArtist}
              />
            } />
            <Route path="/artists/:id" element={
              <DetailPage 
                title="Artist" 
                icon={Music} 
                fields={artistFields} 
                entityName="artists" 
                basePath="/artists"
                fetchFn={api.getArtist}
                deleteFn={api.deleteArtist}
              />
            } />
            <Route path="/artists/:id/edit" element={
              <CreateEditPage 
                title="Edit Artist" 
                icon={Music} 
                fields={artistFields} 
                entityName="artists" 
                basePath="/artists"
                createFn={api.createArtist}
                fetchFn={api.getArtist}
                updateFn={api.updateArtist}
              />
            } />
            
            {/* Projects Routes */}
            <Route path="/projects" element={
              <ListPage 
                title="Projects" 
                icon={FolderKanban} 
                fetchFn={api.getProjects} 
                createFn={api.createProject} 
                deleteFn={api.deleteProject}
                fields={projectFields} 
                entityName="projects" 
                basePath="/projects"
              />
            } />
            <Route path="/projects/new" element={
              <CreateEditPage 
                title="New Project" 
                icon={FolderKanban} 
                fields={projectFields} 
                entityName="projects" 
                basePath="/projects"
                createFn={api.createProject}
              />
            } />
            <Route path="/projects/:id" element={
              <DetailPage 
                title="Project" 
                icon={FolderKanban} 
                fields={projectFields} 
                entityName="projects" 
                basePath="/projects"
                fetchFn={api.getProject}
                deleteFn={api.deleteProject}
              />
            } />
            <Route path="/projects/:id/edit" element={
              <CreateEditPage 
                title="Edit Project" 
                icon={FolderKanban} 
                fields={projectFields} 
                entityName="projects" 
                basePath="/projects"
                createFn={api.createProject}
                fetchFn={api.getProject}
                updateFn={api.updateProject}
              />
            } />
            
            {/* Partners Routes */}
            <Route path="/partners" element={
              <ListPage 
                title="Partners" 
                icon={Handshake} 
                fetchFn={api.getPartners} 
                createFn={api.createPartner}
                deleteFn={() => Promise.resolve()}
                fields={partnerFields} 
                entityName="partners" 
                basePath="/partners"
              />
            } />
            <Route path="/partners/new" element={
              <CreateEditPage 
                title="New Partner" 
                icon={Handshake} 
                fields={partnerFields} 
                entityName="partners" 
                basePath="/partners"
                createFn={api.createPartner}
              />
            } />
            
            {/* Documents Routes */}
            <Route path="/documents" element={
              <ListPage 
                title="Documents" 
                icon={FileText} 
                fetchFn={api.getDocuments} 
                createFn={api.createDocument}
                deleteFn={() => Promise.resolve()}
                fields={documentFields} 
                entityName="documents" 
                basePath="/documents"
              />
            } />
            <Route path="/documents/new" element={
              <CreateEditPage 
                title="New Document" 
                icon={FileText} 
                fields={documentFields} 
                entityName="documents" 
                basePath="/documents"
                createFn={api.createDocument}
              />
            } />
            
            {/* Legal Vault Routes */}
            <Route path="/legal-vault" element={<LegalVaultPage />} />
            
            {/* DSP Ops Routes */}
            <Route path="/dsp-ops" element={<DSPOpsPage />} />
            
            {/* PMS Dashboard Routes */}
            <Route path="/pms" element={<PMSDashboardPage />} />
            <Route path="/pms/planning" element={<PlanningPage />} />
            
            {/* Finance Routes */}
            <Route path="/finance/budgets" element={<FinanceBudgetsPage />} />
            
            {/* Utility Routes */}
            <Route path="/search" element={<SearchPage />} />
            <Route path="/settings" element={<SettingsPageEnhanced />} />
            <Route path="/profile" element={<ProfilePage />} />
            
            {/* SaaS Routes */}
            <Route path="/billing" element={<BillingPage />} />
            <Route path="/billing/success" element={<BillingSuccessPage />} />
            <Route path="/terms" element={<TermsPage />} />
            <Route path="/privacy" element={<PrivacyPage />} />
            <Route path="/cookies" element={<CookiesPage />} />
            
            {/* Admin Routes (Super Admin Only) */}
            <Route path="/admin" element={<AdminDashboard />} />
            <Route path="/admin/tenants" element={<AdminTenantsList />} />
            <Route path="/admin/users" element={<AdminUsersList />} />
            <Route path="/admin/members" element={<WorkspaceMembersPage />} />
            <Route path="/admin/enterprise" element={<EnterpriseAdminPanel />} />
            <Route path="/admin/requests" element={<PendingRequestInbox />} />
            <Route path="/admin/approvals" element={<AdminApprovalsPage />} />
            <Route path="/admin/exports" element={<AdminLCXExports />} />
            
            {/* TICKET 2 - Refactored Cockpit Routes */}
            <Route path="/finance" element={<FinanceCockpit />} />
            <Route path="/legal" element={<LegalCockpit />} />
            <Route path="/communication" element={<CommFeed />} />
            
            {/* AI Intelligence Center */}
            <Route path="/ai" element={<AICockpit />} />
            
            {/* Executive Strategic Dashboard */}
            <Route path="/executive" element={<ExecutiveDashboard />} />
            
            {/* P0 Entry System - Authenticated Entry Routes */}
            <Route path="/requests" element={<MyRequestsPage />} />
            <Route path="/welcome" element={<WelcomeHubPage />} />
            
            {/* Team Matrix Route */}
            <Route path="/team-matrix" element={<TeamMatrixPage />} />
            
            {/* 404 Catch All */}
            <Route path="*" element={<NotFoundPage />} />
          </Routes>
        </main>
      </div>
    </div>
  );
};

// Paywall Check Component - Only for commercial workspaces
const PaywallCheck = () => {
  const { showPaywall } = useSubscription();
  const { isInternal, loading } = useWorkspaceMode();
  const [dismissed, setDismissed] = useState(false);
  
  // Don't show paywall for internal workspaces
  if (loading || isInternal) return null;
  
  if (showPaywall && !dismissed) {
    return <PaywallOverlay onClose={() => setDismissed(true)} />;
  }
  return null;
};

export default AppWithAuth;
