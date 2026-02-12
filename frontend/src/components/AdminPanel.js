// Super Admin Panel for LabelOS SaaS Platform
import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { useAuth } from './Auth';
import {
  Shield, Users, Building, CreditCard, Activity, TrendingUp,
  RefreshCw, Search, Filter, MoreHorizontal, Eye, Edit, Trash2,
  ChevronRight, BarChart3, PieChart, DollarSign, UserPlus, FileArchive
} from 'lucide-react';

const API = process.env.REACT_APP_BACKEND_URL;

// ============== ADMIN DASHBOARD ==============
export const AdminDashboard = () => {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [stats, setStats] = useState(null);
  const [activity, setActivity] = useState(null);
  const [subscriptions, setSubscriptions] = useState(null);
  const [loading, setLoading] = useState(true);

  const fetchData = useCallback(async () => {
    try {
      const [statsRes, activityRes, subsRes] = await Promise.all([
        axios.get(`${API}/api/admin/stats`),
        axios.get(`${API}/api/admin/activity`),
        axios.get(`${API}/api/admin/subscriptions`)
      ]);
      setStats(statsRes.data);
      setActivity(activityRes.data);
      setSubscriptions(subsRes.data);
    } catch (err) {
      console.error('Failed to fetch admin data:', err);
      if (err.response?.status === 403) {
        navigate('/');
      }
    } finally {
      setLoading(false);
    }
  }, [navigate]);

  useEffect(() => {
    if (user?.role !== 'super_admin') {
      navigate('/');
      return;
    }
    fetchData();
  }, [user, navigate, fetchData]);

  if (loading) {
    return (
      <div className="loading-container">
        <div className="cyber-loader"></div>
        <span>Loading Admin Panel...</span>
      </div>
    );
  }

  return (
    <div className="admin-dashboard" data-testid="admin-dashboard">
      <div className="page-title">
        <h1><Shield size={28} /> Super Admin Panel</h1>
        <button onClick={fetchData} className="cyber-btn secondary">
          <RefreshCw size={16} /> Refresh
        </button>
      </div>

      {/* Stats Cards */}
      <div className="admin-stats-grid">
        <StatCard 
          icon={Building} 
          label="Total Tenants" 
          value={stats?.total_tenants || 0}
          color="#00E0C6"
        />
        <StatCard 
          icon={Users} 
          label="Total Users" 
          value={stats?.total_users || 0}
          color="#38bdf8"
        />
        <StatCard 
          icon={CreditCard} 
          label="Active Subscriptions" 
          value={stats?.active_subscriptions || 0}
          color="#4ade80"
        />
        <StatCard 
          icon={UserPlus} 
          label="Trial Users" 
          value={stats?.trial_users || 0}
          color="#fbbf24"
        />
        <StatCard 
          icon={DollarSign} 
          label="Est. MRR" 
          value={`$${stats?.total_revenue_estimate || 0}`}
          color="#a78bfa"
        />
        <StatCard 
          icon={TrendingUp} 
          label="New This Week" 
          value={stats?.new_users_week || 0}
          color="#f472b6"
        />
      </div>

      <div className="admin-grid">
        {/* Subscription Breakdown */}
        <div className="cyber-card admin-card">
          <div className="card-header">
            <h3><PieChart size={18} /> Subscription Breakdown</h3>
          </div>
          <div className="subscription-breakdown">
            <div className="sub-item">
              <span className="sub-label">Active</span>
              <span className="sub-value active">{subscriptions?.by_status?.active || 0}</span>
            </div>
            <div className="sub-item">
              <span className="sub-label">Trialing</span>
              <span className="sub-value trialing">{subscriptions?.by_status?.trialing || 0}</span>
            </div>
            <div className="sub-item">
              <span className="sub-label">Expired</span>
              <span className="sub-value expired">{subscriptions?.by_status?.expired || 0}</span>
            </div>
          </div>
          <div className="plan-breakdown">
            <h4>By Plan</h4>
            <div className="plan-bars">
              {Object.entries(subscriptions?.by_plan || {}).map(([plan, count]) => (
                <div key={plan} className="plan-bar-item">
                  <span>{plan || 'None'}</span>
                  <div className="plan-bar">
                    <div className="plan-bar-fill" style={{ width: `${Math.min(count * 20, 100)}%` }}></div>
                  </div>
                  <span>{count}</span>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Recent Registrations */}
        <div className="cyber-card admin-card">
          <div className="card-header">
            <h3><UserPlus size={18} /> Recent Registrations</h3>
            <button onClick={() => navigate('/admin/users')} className="cyber-link">
              View All <ChevronRight size={14} />
            </button>
          </div>
          <div className="recent-list">
            {activity?.recent_registrations?.slice(0, 5).map(user => (
              <div key={user.id} className="recent-item">
                <div className="user-avatar small">
                  {user.name?.split(' ').map(n => n[0]).join('').toUpperCase().slice(0, 2)}
                </div>
                <div className="recent-info">
                  <span className="recent-name">{user.name}</span>
                  <span className="recent-email">{user.email}</span>
                </div>
                <span className={`role-badge ${user.role}`}>{user.role}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Quick Links */}
      <div className="admin-quick-links">
        <button onClick={() => navigate('/admin/tenants')} className="quick-link">
          <Building size={20} />
          <span>Manage Tenants</span>
        </button>
        <button onClick={() => navigate('/admin/users')} className="quick-link">
          <Users size={20} />
          <span>Manage Users</span>
        </button>
        <button onClick={() => navigate('/billing')} className="quick-link">
          <CreditCard size={20} />
          <span>Billing Overview</span>
        </button>
        <button onClick={() => navigate('/admin/exports')} className="quick-link" data-testid="exports-link">
          <FileArchive size={20} />
          <span>Export Certifié (LCX)</span>
        </button>
      </div>
    </div>
  );
};

// ============== STAT CARD ==============
const StatCard = ({ icon: Icon, label, value, color }) => (
  <div className="admin-stat-card">
    <div className="stat-icon" style={{ background: `${color}20`, color }}>
      <Icon size={24} />
    </div>
    <div className="stat-content">
      <span className="stat-value">{value}</span>
      <span className="stat-label">{label}</span>
    </div>
  </div>
);

// ============== TENANTS LIST ==============
export const AdminTenantsList = () => {
  const navigate = useNavigate();
  const [tenants, setTenants] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState('');

  useEffect(() => {
    axios.get(`${API}/api/admin/tenants`)
      .then(res => setTenants(res.data))
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  const filteredTenants = tenants.filter(t => 
    t.name.toLowerCase().includes(filter.toLowerCase()) ||
    t.owner_email.toLowerCase().includes(filter.toLowerCase())
  );

  if (loading) {
    return <div className="loading-container"><div className="cyber-loader"></div></div>;
  }

  return (
    <div className="admin-list-page" data-testid="admin-tenants">
      <div className="page-title">
        <h1><Building size={24} /> Tenants</h1>
      </div>

      <div className="list-toolbar">
        <div className="search-box">
          <Search size={16} />
          <input 
            type="text" 
            placeholder="Search tenants..."
            value={filter}
            onChange={e => setFilter(e.target.value)}
          />
        </div>
      </div>

      <div className="cyber-card">
        <table className="admin-table">
          <thead>
            <tr>
              <th>Name</th>
              <th>Owner</th>
              <th>Users</th>
              <th>Status</th>
              <th>Plan</th>
              <th>Created</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {filteredTenants.map(tenant => (
              <tr key={tenant.id}>
                <td><strong>{tenant.name}</strong></td>
                <td>{tenant.owner_email}</td>
                <td>{tenant.user_count}</td>
                <td>
                  <span className={`status-pill ${tenant.subscription_status}`}>
                    {tenant.subscription_status}
                  </span>
                </td>
                <td>{tenant.subscription_plan || '-'}</td>
                <td>{new Date(tenant.created_at).toLocaleDateString()}</td>
                <td>
                  <button className="action-btn"><Eye size={14} /></button>
                  <button className="action-btn"><Edit size={14} /></button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};

// ============== USERS LIST ==============
export const AdminUsersList = () => {
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState('');

  const fetchUsers = useCallback(async () => {
    try {
      const res = await axios.get(`${API}/api/admin/users`);
      setUsers(res.data);
    } catch (err) {
      console.error('Failed to fetch users:', err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchUsers();
  }, [fetchUsers]);

  const handleDelete = async (userId) => {
    if (window.confirm('Delete this user?')) {
      try {
        await axios.delete(`${API}/api/admin/users/${userId}`);
        fetchUsers();
      } catch (err) {
        alert(err.response?.data?.detail || 'Failed to delete user');
      }
    }
  };

  const filteredUsers = users.filter(u => 
    u.name.toLowerCase().includes(filter.toLowerCase()) ||
    u.email.toLowerCase().includes(filter.toLowerCase())
  );

  if (loading) {
    return <div className="loading-container"><div className="cyber-loader"></div></div>;
  }

  return (
    <div className="admin-list-page" data-testid="admin-users">
      <div className="page-title">
        <h1><Users size={24} /> Users</h1>
      </div>

      <div className="list-toolbar">
        <div className="search-box">
          <Search size={16} />
          <input 
            type="text" 
            placeholder="Search users..."
            value={filter}
            onChange={e => setFilter(e.target.value)}
          />
        </div>
      </div>

      <div className="cyber-card">
        <table className="admin-table">
          <thead>
            <tr>
              <th>User</th>
              <th>Email</th>
              <th>Role</th>
              <th>Tenant</th>
              <th>Status</th>
              <th>Last Login</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {filteredUsers.map(user => (
              <tr key={user.id}>
                <td>
                  <div className="user-cell">
                    <div className="user-avatar small">
                      {user.name?.split(' ').map(n => n[0]).join('').toUpperCase().slice(0, 2)}
                    </div>
                    <strong>{user.name}</strong>
                  </div>
                </td>
                <td>{user.email}</td>
                <td><span className={`role-badge ${user.role}`}>{user.role}</span></td>
                <td>{user.tenant_name}</td>
                <td>
                  <span className={`status-pill ${user.subscription_status}`}>
                    {user.subscription_status}
                  </span>
                </td>
                <td>{user.last_login ? new Date(user.last_login).toLocaleDateString() : 'Never'}</td>
                <td>
                  <button className="action-btn"><Eye size={14} /></button>
                  <button className="action-btn"><Edit size={14} /></button>
                  <button className="action-btn danger" onClick={() => handleDelete(user.id)}>
                    <Trash2 size={14} />
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};

export default { AdminDashboard, AdminTenantsList, AdminUsersList };
