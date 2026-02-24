/**
 * LabelOS AppShell — Main Application Container
 * Implements BLUEPRINT_INTERFACE.md specifications
 * 
 * This is the new structural shell that will progressively
 * replace the existing layout without breaking functionality.
 */
import React, { useState, useCallback } from 'react';
import { NavLink, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../Auth';
import { useWorkspaceMode } from '../WorkspaceMode';
import {
  LayoutDashboard, Music, FolderKanban, FileText, Wallet,
  Users, Shield, Settings, LogOut, Menu, X, ChevronDown,
  FileArchive, Bell, MessageSquare, HelpCircle, Briefcase,
  Scale, Megaphone, BarChart3, Building2, Brain, Target
} from 'lucide-react';
import './AppShell.css';

// Navigation configuration by role
const COCKPIT_NAV = [
  { id: 'dashboard', label: 'Tableau de Bord', icon: LayoutDashboard, path: '/', roles: ['*'] },
  { id: 'ar', label: 'A&R', icon: Music, path: '/cockpit/ar', roles: ['SUPER_ADMIN', 'LABEL_ADMIN', 'A_AND_R'] },
  { id: 'finance', label: 'Finance', icon: Wallet, path: '/cockpit/finance', roles: ['SUPER_ADMIN', 'LABEL_ADMIN', 'FINANCE'] },
  { id: 'legal', label: 'Juridique', icon: Scale, path: '/cockpit/legal', roles: ['SUPER_ADMIN', 'LABEL_ADMIN', 'LEGAL'] },
  { id: 'marketing', label: 'Marketing', icon: Megaphone, path: '/cockpit/marketing', roles: ['SUPER_ADMIN', 'LABEL_ADMIN', 'MARKETING'] },
  { id: 'executive', label: 'Direction', icon: BarChart3, path: '/executive', roles: ['SUPER_ADMIN', 'LABEL_ADMIN'] },
];

const MODULE_NAV = {
  creation: {
    label: 'Création',
    items: [
      { id: 'artists', label: 'Artistes', icon: Music, path: '/artists', roles: ['*'] },
      { id: 'projects', label: 'Projets', icon: FolderKanban, path: '/projects', roles: ['*'] },
      { id: 'releases', label: 'Releases', icon: Briefcase, path: '/releases', roles: ['*'] },
    ]
  },
  gestion: {
    label: 'Gestion',
    items: [
      { id: 'contracts', label: 'Contrats', icon: FileText, path: '/legal-vault', roles: ['SUPER_ADMIN', 'LABEL_ADMIN', 'LEGAL', 'A_AND_R'] },
      { id: 'finance', label: 'Finance', icon: Wallet, path: '/finance', roles: ['SUPER_ADMIN', 'LABEL_ADMIN', 'FINANCE'] },
      { id: 'planning', label: 'Planning', icon: FolderKanban, path: '/planning', roles: ['*'] },
    ]
  },
  systeme: {
    label: 'Intelligence',
    items: [
      { id: 'executive', label: 'Stratégie & Risques', icon: Target, path: '/executive', roles: ['SUPER_ADMIN', 'LABEL_ADMIN'] },
      { id: 'ai', label: 'Assistant IA', icon: Brain, path: '/ai', roles: ['SUPER_ADMIN', 'LABEL_ADMIN'] },
      { id: 'team', label: 'Équipe', icon: Users, path: '/workspace/members', roles: ['SUPER_ADMIN', 'LABEL_ADMIN'] },
      { id: 'exports', label: 'Exports LCX', icon: FileArchive, path: '/admin/exports', roles: ['SUPER_ADMIN', 'LABEL_ADMIN', 'LEGAL'] },
      { id: 'settings', label: 'Paramètres', icon: Settings, path: '/settings', roles: ['*'] },
    ]
  }
};

// Check if user has access to nav item
const hasAccess = (roles, userRole) => {
  if (roles.includes('*')) return true;
  return roles.includes(userRole);
};

// Sidebar Component
const Sidebar = ({ collapsed, onToggle, userRole, workspace }) => {
  const location = useLocation();
  const navigate = useNavigate();
  const [expandedGroups, setExpandedGroups] = useState(['creation', 'gestion', 'systeme']);
  
  const toggleGroup = (groupId) => {
    setExpandedGroups(prev => 
      prev.includes(groupId) 
        ? prev.filter(id => id !== groupId)
        : [...prev, groupId]
    );
  };
  
  const isActive = (path) => {
    if (path === '/') return location.pathname === '/';
    return location.pathname.startsWith(path);
  };
  
  return (
    <aside className={`los-sidebar ${collapsed ? 'los-sidebar--collapsed' : ''}`}>
      {/* Workspace Header */}
      <div className="los-sidebar__header">
        <div className="los-sidebar__workspace">
          <div className="los-sidebar__workspace-logo">
            <Building2 size={20} />
          </div>
          {!collapsed && (
            <div className="los-sidebar__workspace-info">
              <span className="los-sidebar__workspace-name">
                {workspace?.name || 'LabelOS'}
              </span>
              <span className="los-sidebar__workspace-plan">
                {workspace?.plan || 'Pro'}
              </span>
            </div>
          )}
        </div>
        <button 
          className="los-sidebar__toggle"
          onClick={onToggle}
          aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
        >
          {collapsed ? <Menu size={18} /> : <X size={18} />}
        </button>
      </div>
      
      {/* Cockpit Selector */}
      <nav className="los-sidebar__cockpits">
        {!collapsed && <div className="los-sidebar__section-label">Cockpits</div>}
        {COCKPIT_NAV.filter(item => hasAccess(item.roles, userRole)).map(item => (
          <NavLink
            key={item.id}
            to={item.path}
            className={({ isActive }) => 
              `los-sidebar__item ${isActive ? 'los-sidebar__item--active' : ''}`
            }
            title={collapsed ? item.label : undefined}
          >
            <item.icon size={20} />
            {!collapsed && <span>{item.label}</span>}
          </NavLink>
        ))}
      </nav>
      
      <div className="los-sidebar__divider" />
      
      {/* Module Navigation */}
      <nav className="los-sidebar__modules">
        {Object.entries(MODULE_NAV).map(([groupId, group]) => {
          const visibleItems = group.items.filter(item => hasAccess(item.roles, userRole));
          if (visibleItems.length === 0) return null;
          
          const isExpanded = expandedGroups.includes(groupId);
          
          return (
            <div key={groupId} className="los-sidebar__group">
              {!collapsed && (
                <button 
                  className="los-sidebar__group-header"
                  onClick={() => toggleGroup(groupId)}
                >
                  <span>{group.label}</span>
                  <ChevronDown 
                    size={14} 
                    className={`los-sidebar__group-chevron ${isExpanded ? 'los-sidebar__group-chevron--expanded' : ''}`}
                  />
                </button>
              )}
              {(collapsed || isExpanded) && (
                <div className="los-sidebar__group-items">
                  {visibleItems.map(item => (
                    <NavLink
                      key={item.id}
                      to={item.path}
                      className={({ isActive }) => 
                        `los-sidebar__item ${isActive ? 'los-sidebar__item--active' : ''}`
                      }
                      title={collapsed ? item.label : undefined}
                    >
                      <item.icon size={18} />
                      {!collapsed && <span>{item.label}</span>}
                    </NavLink>
                  ))}
                </div>
              )}
            </div>
          );
        })}
      </nav>
      
      {/* Footer */}
      <div className="los-sidebar__footer">
        <NavLink to="/settings" className="los-sidebar__footer-item" title="Paramètres">
          <Settings size={18} />
          {!collapsed && <span>Paramètres</span>}
        </NavLink>
      </div>
    </aside>
  );
};

// TopBar Component
const TopBar = ({ onMenuClick, user, onLogout, notificationCount = 0 }) => {
  const [showUserMenu, setShowUserMenu] = useState(false);
  const navigate = useNavigate();
  
  return (
    <header className="los-topbar">
      <div className="los-topbar__left">
        <button className="los-topbar__menu-btn" onClick={onMenuClick}>
          <Menu size={20} />
        </button>
        <div className="los-topbar__logo">
          <span className="los-topbar__logo-text">LabelOS</span>
        </div>
      </div>
      
      <div className="los-topbar__right">
        <button className="los-topbar__action" title="Aide">
          <HelpCircle size={20} />
        </button>
        <button className="los-topbar__action los-topbar__notifications" title="Notifications">
          <Bell size={20} />
          {notificationCount > 0 && (
            <span className="los-topbar__badge">{notificationCount > 99 ? '99+' : notificationCount}</span>
          )}
        </button>
        
        <div className="los-topbar__user">
          <button 
            className="los-topbar__user-btn"
            onClick={() => setShowUserMenu(!showUserMenu)}
          >
            <div className="los-topbar__avatar">
              {user?.full_name?.charAt(0) || 'U'}
            </div>
            <ChevronDown size={14} />
          </button>
          
          {showUserMenu && (
            <div className="los-topbar__user-menu">
              <div className="los-topbar__user-info">
                <span className="los-topbar__user-name">{user?.full_name || 'Utilisateur'}</span>
                <span className="los-topbar__user-email">{user?.email}</span>
              </div>
              <div className="los-topbar__user-divider" />
              <button onClick={() => { navigate('/settings'); setShowUserMenu(false); }}>
                <Settings size={16} />
                Paramètres
              </button>
              <button onClick={() => { navigate('/billing'); setShowUserMenu(false); }}>
                <Wallet size={16} />
                Facturation
              </button>
              <div className="los-topbar__user-divider" />
              <button onClick={onLogout} className="los-topbar__logout">
                <LogOut size={16} />
                Déconnexion
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
};

// Main AppShell Export
export const LabelOSShell = ({ children }) => {
  const { user, logout } = useAuth();
  const { workspaceMode } = useWorkspaceMode();
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  
  // Get user role from membership or default
  const userRole = user?.role || 'VIEWER';
  
  // Workspace info (would come from context in real app)
  const workspace = {
    name: workspaceMode === 'INTERNAL' ? 'Factory Maker' : 'Mon Label',
    plan: workspaceMode === 'INTERNAL' ? 'Internal' : 'Pro'
  };
  
  const handleLogout = useCallback(() => {
    logout();
  }, [logout]);
  
  return (
    <div className={`los-shell ${sidebarCollapsed ? 'los-shell--collapsed' : ''}`}>
      <TopBar 
        onMenuClick={() => setMobileMenuOpen(!mobileMenuOpen)}
        user={user}
        onLogout={handleLogout}
        notificationCount={3}
      />
      
      <div className="los-shell__body">
        <Sidebar 
          collapsed={sidebarCollapsed}
          onToggle={() => setSidebarCollapsed(!sidebarCollapsed)}
          userRole={userRole}
          workspace={workspace}
        />
        
        {/* Mobile overlay */}
        {mobileMenuOpen && (
          <div 
            className="los-shell__overlay"
            onClick={() => setMobileMenuOpen(false)}
          />
        )}
        
        <main className="los-shell__main">
          {children}
        </main>
      </div>
    </div>
  );
};

export default LabelOSShell;
