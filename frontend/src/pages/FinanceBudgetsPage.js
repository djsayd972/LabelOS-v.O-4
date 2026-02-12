// LabelOS P0-3 - Finance Budgets Page
// Route: /finance/budgets
// Project budgets overview with alerts

import { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../components/Auth';
import { 
  DollarSign, AlertTriangle, TrendingUp, TrendingDown,
  PieChart, ArrowRight, RefreshCw, FileText, Filter
} from 'lucide-react';
import './FinanceBudgetsPage.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

// Budget progress bar
const BudgetBar = ({ spent, estimated, showPercent = true }) => {
  const percent = estimated > 0 ? Math.round((spent / estimated) * 100) : 0;
  const isOver = percent > 100;
  const isWarning = percent >= 80 && percent <= 100;
  
  return (
    <div className="budget-bar-container">
      <div className="budget-bar">
        <div 
          className={`budget-progress ${isOver ? 'over' : isWarning ? 'warning' : ''}`}
          style={{ width: `${Math.min(percent, 100)}%` }}
        />
      </div>
      {showPercent && (
        <span className={`budget-percent ${isOver ? 'over' : isWarning ? 'warning' : ''}`}>
          {percent}%
        </span>
      )}
    </div>
  );
};

// Project budget card
const ProjectBudgetCard = ({ project, onClick }) => {
  const spent = project.budget_spent || 0;
  const estimated = project.budget_estimated || 0;
  const delta = estimated - spent;
  const percent = estimated > 0 ? Math.round((spent / estimated) * 100) : 0;
  const isOver = percent > 100;
  
  return (
    <div 
      className={`project-budget-card ${isOver ? 'over-budget' : ''}`}
      onClick={onClick}
      data-testid={`budget-${project.id}`}
    >
      <div className="card-header">
        <h4>{project.name}</h4>
        {isOver && (
          <span className="over-badge">
            <AlertTriangle size={14} /> Dépassement
          </span>
        )}
      </div>
      
      <BudgetBar spent={spent} estimated={estimated} />
      
      <div className="budget-values">
        <div className="value-item">
          <span className="label">Dépensé</span>
          <span className="value spent">€{spent.toLocaleString()}</span>
        </div>
        <div className="value-item">
          <span className="label">Budget</span>
          <span className="value">€{estimated.toLocaleString()}</span>
        </div>
        <div className="value-item">
          <span className="label">Delta</span>
          <span className={`value ${delta < 0 ? 'negative' : 'positive'}`}>
            {delta < 0 ? '-' : '+'}€{Math.abs(delta).toLocaleString()}
          </span>
        </div>
      </div>
      
      {project.status && (
        <div className="project-status">
          <span className={`status-badge ${project.status.toLowerCase()}`}>
            {project.status}
          </span>
        </div>
      )}
    </div>
  );
};

// Alert item
const BudgetAlert = ({ alert }) => (
  <div className={`budget-alert ${alert.severity}`}>
    <AlertTriangle size={18} />
    <div className="alert-content">
      <h4>{alert.title}</h4>
      <p>{alert.message}</p>
    </div>
    <span className="alert-value">
      {alert.value}
    </span>
  </div>
);

// Main Finance Budgets Page
export const FinanceBudgetsPage = () => {
  const navigate = useNavigate();
  const { token, user } = useAuth();
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState('all');
  const [summary, setSummary] = useState({
    totalBudget: 0,
    totalSpent: 0,
    overBudgetCount: 0,
    atRiskCount: 0
  });

  // Fetch projects with budget data
  const fetchData = useCallback(async () => {
    if (!token) return;
    setLoading(true);
    
    try {
      const res = await fetch(`${API_URL}/api/projects`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      
      if (res.ok) {
        const data = await res.json();
        const projectsList = Array.isArray(data) ? data : [];
        
        // Calculate summary
        let totalBudget = 0;
        let totalSpent = 0;
        let overBudgetCount = 0;
        let atRiskCount = 0;
        
        projectsList.forEach(p => {
          const budget = p.budget_estimated || 0;
          const spent = p.budget_spent || 0;
          totalBudget += budget;
          totalSpent += spent;
          
          if (budget > 0) {
            const percent = (spent / budget) * 100;
            if (percent > 100) overBudgetCount++;
            else if (percent >= 80) atRiskCount++;
          }
        });
        
        setProjects(projectsList);
        setSummary({
          totalBudget,
          totalSpent,
          overBudgetCount,
          atRiskCount
        });
      }
    } catch (err) {
      console.error('Failed to fetch projects:', err);
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  // Filter projects
  const filteredProjects = projects.filter(p => {
    if (filter === 'all') return true;
    const percent = p.budget_estimated > 0 
      ? (p.budget_spent / p.budget_estimated) * 100 
      : 0;
    if (filter === 'over') return percent > 100;
    if (filter === 'risk') return percent >= 80 && percent <= 100;
    if (filter === 'ok') return percent < 80;
    return true;
  });

  // Generate alerts
  const alerts = projects
    .filter(p => {
      const percent = p.budget_estimated > 0 
        ? (p.budget_spent / p.budget_estimated) * 100 
        : 0;
      return percent >= 80;
    })
    .map(p => {
      const percent = Math.round((p.budget_spent / p.budget_estimated) * 100);
      return {
        id: p.id,
        title: p.name,
        message: percent > 100 
          ? `Budget dépassé de ${percent - 100}%` 
          : `Budget utilisé à ${percent}%`,
        severity: percent > 100 ? 'critical' : 'warning',
        value: `${percent}%`
      };
    })
    .sort((a, b) => {
      if (a.severity === 'critical' && b.severity !== 'critical') return -1;
      return 0;
    });

  const overallPercent = summary.totalBudget > 0 
    ? Math.round((summary.totalSpent / summary.totalBudget) * 100)
    : 0;

  return (
    <div className="finance-budgets-page" data-testid="finance-budgets-page">
      {/* Header */}
      <header className="page-header">
        <div className="header-left">
          <DollarSign size={28} />
          <div>
            <h1>Budgets</h1>
            <p>Suivi budgétaire par projet</p>
          </div>
        </div>
        <div className="header-right">
          <button onClick={fetchData} className="btn-refresh">
            <RefreshCw size={18} />
          </button>
          <button onClick={() => navigate('/legal-vault')} className="btn-secondary">
            <FileText size={18} /> Documents
          </button>
        </div>
      </header>

      {/* Summary Cards */}
      <section className="summary-section">
        <div className="summary-card total">
          <div className="summary-icon">
            <PieChart size={24} />
          </div>
          <div className="summary-content">
            <span className="summary-label">Budget Total</span>
            <span className="summary-value">€{summary.totalBudget.toLocaleString()}</span>
            <BudgetBar spent={summary.totalSpent} estimated={summary.totalBudget} showPercent={false} />
          </div>
          <span className="summary-percent">{overallPercent}%</span>
        </div>

        <div className="summary-card spent">
          <div className="summary-icon">
            <TrendingDown size={24} />
          </div>
          <div className="summary-content">
            <span className="summary-label">Total Dépensé</span>
            <span className="summary-value">€{summary.totalSpent.toLocaleString()}</span>
          </div>
        </div>

        <div className={`summary-card ${summary.overBudgetCount > 0 ? 'alert' : 'ok'}`}>
          <div className="summary-icon">
            <AlertTriangle size={24} />
          </div>
          <div className="summary-content">
            <span className="summary-label">Dépassements</span>
            <span className="summary-value">{summary.overBudgetCount}</span>
          </div>
        </div>

        <div className={`summary-card ${summary.atRiskCount > 0 ? 'warning' : 'ok'}`}>
          <div className="summary-icon">
            <TrendingUp size={24} />
          </div>
          <div className="summary-content">
            <span className="summary-label">À risque (&gt;80%)</span>
            <span className="summary-value">{summary.atRiskCount}</span>
          </div>
        </div>
      </section>

      {/* Alerts Section */}
      {alerts.length > 0 && (
        <section className="alerts-section">
          <h2><AlertTriangle size={20} /> Alertes Budget</h2>
          <div className="alerts-list">
            {alerts.slice(0, 5).map(alert => (
              <BudgetAlert key={alert.id} alert={alert} />
            ))}
          </div>
        </section>
      )}

      {/* Projects Grid */}
      <section className="projects-section">
        <div className="section-header">
          <h2>Budgets par Projet</h2>
          <div className="filter-group">
            <Filter size={16} />
            <select value={filter} onChange={e => setFilter(e.target.value)}>
              <option value="all">Tous ({projects.length})</option>
              <option value="over">Dépassements ({summary.overBudgetCount})</option>
              <option value="risk">À risque ({summary.atRiskCount})</option>
              <option value="ok">OK ({projects.length - summary.overBudgetCount - summary.atRiskCount})</option>
            </select>
          </div>
        </div>

        {loading ? (
          <div className="loading-state">
            <div className="spinner"></div>
            <p>Chargement...</p>
          </div>
        ) : filteredProjects.length === 0 ? (
          <div className="empty-state">
            <PieChart size={48} />
            <p>Aucun projet avec budget</p>
            <button onClick={() => navigate('/projects/new')} className="btn-primary">
              Créer un projet
            </button>
          </div>
        ) : (
          <div className="projects-grid">
            {filteredProjects.map(project => (
              <ProjectBudgetCard
                key={project.id}
                project={project}
                onClick={() => navigate(`/projects/${project.id}`)}
              />
            ))}
          </div>
        )}
      </section>
    </div>
  );
};

export default FinanceBudgetsPage;
