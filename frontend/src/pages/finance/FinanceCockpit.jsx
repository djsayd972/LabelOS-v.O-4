/**
 * LabelOS Finance Cockpit Page — Refactored with UI Kit
 * TICKET 2: Apple-level UX, WCAG AA compliant
 */
import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { 
  Wallet, Plus, Search, Filter, ChevronRight, 
  TrendingUp, TrendingDown, DollarSign, Receipt,
  AlertCircle, Loader2, PieChart, ArrowUpRight,
  CheckCircle, Clock, XCircle
} from 'lucide-react';
import { useAuth } from '@/components/Auth';
import axios from 'axios';
import './FinanceCockpit.css';

const API = process.env.REACT_APP_BACKEND_URL;

// Status configuration
const EXPENSE_STATUS = {
  pending: { label: 'En attente', color: 'yellow', icon: Clock },
  approved: { label: 'Approuvé', color: 'green', icon: CheckCircle },
  rejected: { label: 'Rejeté', color: 'red', icon: XCircle },
};

// ============== STAT CARD ==============
const StatCard = ({ icon: Icon, label, value, trend, variant = 'default' }) => (
  <div className={`los-finance-stat los-finance-stat--${variant}`}>
    <div className="los-finance-stat__icon">
      <Icon size={20} />
    </div>
    <div className="los-finance-stat__content">
      <span className="los-finance-stat__value">{value}</span>
      <span className="los-finance-stat__label">{label}</span>
    </div>
    {trend !== undefined && (
      <div className={`los-finance-stat__trend ${trend >= 0 ? 'los-finance-stat__trend--up' : 'los-finance-stat__trend--down'}`}>
        {trend >= 0 ? <TrendingUp size={14} /> : <TrendingDown size={14} />}
        <span>{Math.abs(trend)}%</span>
      </div>
    )}
  </div>
);

// ============== EXPENSE ROW ==============
const ExpenseRow = ({ expense, onView }) => {
  const status = EXPENSE_STATUS[expense.status] || EXPENSE_STATUS.pending;
  const StatusIcon = status.icon;

  return (
    <button 
      className="los-expense-row" 
      onClick={() => onView(expense)}
      data-testid={`expense-row-${expense.id}`}
    >
      <div className="los-expense-row__icon">
        <Receipt size={18} />
      </div>
      <div className="los-expense-row__info">
        <span className="los-expense-row__desc">{expense.description || 'Sans description'}</span>
        <span className="los-expense-row__meta">
          {expense.category && <span>{expense.category}</span>}
          {expense.date && (
            <>
              <span className="los-expense-row__separator">•</span>
              <span>{new Date(expense.date).toLocaleDateString('fr-FR')}</span>
            </>
          )}
        </span>
      </div>
      <div className="los-expense-row__amount">
        {new Intl.NumberFormat('fr-FR', { style: 'currency', currency: 'EUR' }).format(expense.amount || 0)}
      </div>
      <div className={`los-expense-row__status los-expense-row__status--${status.color}`}>
        <StatusIcon size={12} />
        {status.label}
      </div>
      <ArrowUpRight size={14} className="los-expense-row__arrow" />
    </button>
  );
};

// ============== BUDGET CARD ==============
const BudgetCard = ({ budget, onClick }) => {
  const spent = budget.spent || 0;
  const total = budget.total || 1;
  const percentage = Math.min((spent / total) * 100, 100);
  const isOverBudget = spent > total;

  return (
    <button className="los-budget-card" onClick={() => onClick(budget)} data-testid={`budget-${budget.id}`}>
      <div className="los-budget-card__header">
        <span className="los-budget-card__name">{budget.name || 'Budget'}</span>
        <span className={`los-budget-card__percentage ${isOverBudget ? 'los-budget-card__percentage--over' : ''}`}>
          {percentage.toFixed(0)}%
        </span>
      </div>
      <div className="los-budget-card__bar">
        <div 
          className={`los-budget-card__progress ${isOverBudget ? 'los-budget-card__progress--over' : ''}`}
          style={{ width: `${Math.min(percentage, 100)}%` }}
        />
      </div>
      <div className="los-budget-card__footer">
        <span className="los-budget-card__spent">
          {new Intl.NumberFormat('fr-FR', { style: 'currency', currency: 'EUR' }).format(spent)}
        </span>
        <span className="los-budget-card__total">
          / {new Intl.NumberFormat('fr-FR', { style: 'currency', currency: 'EUR' }).format(total)}
        </span>
      </div>
    </button>
  );
};

// ============== EMPTY STATE ==============
const EmptyState = ({ type, onCreateClick }) => (
  <div className="los-empty-state" data-testid={`${type}-empty`}>
    <div className="los-empty-state__icon">
      {type === 'budgets' ? <PieChart size={48} /> : <Receipt size={48} />}
    </div>
    <h3 className="los-empty-state__title">
      {type === 'budgets' ? 'Aucun budget' : 'Aucune dépense'}
    </h3>
    <p className="los-empty-state__text">
      {type === 'budgets' 
        ? 'Créez votre premier budget pour suivre vos dépenses.'
        : 'Enregistrez votre première dépense pour commencer.'
      }
    </p>
    <button className="los-empty-state__btn" onClick={onCreateClick}>
      <Plus size={18} />
      {type === 'budgets' ? 'Créer un budget' : 'Ajouter une dépense'}
    </button>
  </div>
);

// ============== MAIN COMPONENT ==============
export const FinanceCockpit = () => {
  const navigate = useNavigate();
  const { token } = useAuth();
  const [budgets, setBudgets] = useState([]);
  const [expenses, setExpenses] = useState([]);
  const [stats, setStats] = useState({ total_budget: 0, total_spent: 0, pending_count: 0 });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [activeTab, setActiveTab] = useState('overview');

  const fetchData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const headers = token ? { Authorization: `Bearer ${token}` } : {};
      
      const [budgetsRes, expensesRes] = await Promise.all([
        axios.get(`${API}/api/finance/budgets`, { headers }).catch(() => ({ data: { budgets: [] } })),
        axios.get(`${API}/api/finance/expenses`, { headers }).catch(() => ({ data: { expenses: [] } })),
      ]);
      
      // API returns { budgets: [...] } and { expenses: [...] }
      const budgetsData = budgetsRes.data?.budgets || budgetsRes.data || [];
      const expensesData = expensesRes.data?.expenses || expensesRes.data || [];
      
      setBudgets(Array.isArray(budgetsData) ? budgetsData : []);
      setExpenses(Array.isArray(expensesData) ? expensesData : []);
      
      // Calculate stats
      const budgetsList = Array.isArray(budgetsData) ? budgetsData : [];
      const expensesList = Array.isArray(expensesData) ? expensesData : [];
      const totalBudget = budgetsList.reduce((sum, b) => sum + (b.total_amount || b.total || 0), 0);
      const totalSpent = expensesList.filter(e => e.status === 'approved').reduce((sum, e) => sum + (e.amount || 0), 0);
      const pendingCount = expensesList.filter(e => e.status === 'pending').length;
      
      setStats({ total_budget: totalBudget, total_spent: totalSpent, pending_count: pendingCount });
    } catch (err) {
      setError('Erreur lors du chargement des données financières');
      console.error('Failed to fetch finance data:', err);
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  // Loading State
  if (loading) {
    return (
      <div className="los-finance los-finance--loading" data-testid="finance-loading">
        <div className="los-finance__loader">
          <Loader2 className="los-finance__spinner" />
          <span>Chargement des finances...</span>
        </div>
      </div>
    );
  }

  return (
    <div className="los-finance" data-testid="finance-cockpit">
      {/* Page Header */}
      <div className="los-finance__header">
        <div className="los-finance__title-group">
          <h1 className="los-finance__title">Finance</h1>
          <p className="los-finance__subtitle">Gestion budgétaire et suivi des dépenses</p>
        </div>
        <div className="los-finance__actions">
          <button 
            className="los-finance__action-btn los-finance__action-btn--secondary"
            onClick={() => navigate('/finance/budgets')}
          >
            <PieChart size={16} />
            Budgets
          </button>
          <button 
            className="los-finance__action-btn"
            onClick={() => navigate('/finance/expenses/new')}
            data-testid="create-expense-btn"
          >
            <Plus size={18} />
            Nouvelle dépense
          </button>
        </div>
      </div>

      {/* Error Alert */}
      {error && (
        <div className="los-finance__alert" role="alert" data-testid="finance-error">
          <AlertCircle size={16} />
          <span>{error}</span>
          <button onClick={() => setError(null)} aria-label="Fermer">×</button>
        </div>
      )}

      {/* Stats Row */}
      <div className="los-finance__stats">
        <StatCard 
          icon={Wallet} 
          label="Budget total" 
          value={new Intl.NumberFormat('fr-FR', { style: 'currency', currency: 'EUR' }).format(stats.total_budget)}
          variant="primary"
        />
        <StatCard 
          icon={DollarSign} 
          label="Dépensé" 
          value={new Intl.NumberFormat('fr-FR', { style: 'currency', currency: 'EUR' }).format(stats.total_spent)}
          trend={stats.total_budget > 0 ? -Math.round((stats.total_spent / stats.total_budget) * 100) : 0}
        />
        <StatCard 
          icon={Clock} 
          label="En attente" 
          value={stats.pending_count}
          variant={stats.pending_count > 0 ? 'warning' : 'default'}
        />
        <StatCard 
          icon={TrendingUp} 
          label="Disponible" 
          value={new Intl.NumberFormat('fr-FR', { style: 'currency', currency: 'EUR' }).format(Math.max(0, stats.total_budget - stats.total_spent))}
          variant="success"
        />
      </div>

      {/* Tabs */}
      <div className="los-finance__tabs">
        <button 
          className={`los-finance__tab ${activeTab === 'overview' ? 'los-finance__tab--active' : ''}`}
          onClick={() => setActiveTab('overview')}
        >
          Vue d'ensemble
        </button>
        <button 
          className={`los-finance__tab ${activeTab === 'budgets' ? 'los-finance__tab--active' : ''}`}
          onClick={() => setActiveTab('budgets')}
        >
          Budgets ({budgets.length})
        </button>
        <button 
          className={`los-finance__tab ${activeTab === 'expenses' ? 'los-finance__tab--active' : ''}`}
          onClick={() => setActiveTab('expenses')}
        >
          Dépenses ({expenses.length})
        </button>
      </div>

      {/* Content */}
      <div className="los-finance__content">
        {activeTab === 'overview' && (
          <div className="los-finance__overview">
            {/* Recent Budgets */}
            <div className="los-finance__section">
              <div className="los-finance__section-header">
                <h2>Budgets récents</h2>
                <Link to="/finance/budgets" className="los-finance__section-link">
                  Voir tout <ChevronRight size={14} />
                </Link>
              </div>
              {budgets.length > 0 ? (
                <div className="los-finance__budgets-grid">
                  {budgets.slice(0, 3).map(budget => (
                    <BudgetCard key={budget.id} budget={budget} onClick={() => navigate(`/finance/budgets/${budget.id}`)} />
                  ))}
                </div>
              ) : (
                <EmptyState type="budgets" onCreateClick={() => navigate('/finance/budgets/new')} />
              )}
            </div>

            {/* Recent Expenses */}
            <div className="los-finance__section">
              <div className="los-finance__section-header">
                <h2>Dépenses récentes</h2>
                <Link to="/finance/expenses" className="los-finance__section-link">
                  Voir tout <ChevronRight size={14} />
                </Link>
              </div>
              {expenses.length > 0 ? (
                <div className="los-finance__expenses-list">
                  {expenses.slice(0, 5).map(expense => (
                    <ExpenseRow key={expense.id} expense={expense} onView={() => {}} />
                  ))}
                </div>
              ) : (
                <EmptyState type="expenses" onCreateClick={() => navigate('/finance/expenses/new')} />
              )}
            </div>
          </div>
        )}

        {activeTab === 'budgets' && (
          budgets.length > 0 ? (
            <div className="los-finance__budgets-grid los-finance__budgets-grid--full">
              {budgets.map(budget => (
                <BudgetCard key={budget.id} budget={budget} onClick={() => navigate(`/finance/budgets/${budget.id}`)} />
              ))}
            </div>
          ) : (
            <EmptyState type="budgets" onCreateClick={() => navigate('/finance/budgets/new')} />
          )
        )}

        {activeTab === 'expenses' && (
          expenses.length > 0 ? (
            <div className="los-finance__expenses-list">
              {expenses.map(expense => (
                <ExpenseRow key={expense.id} expense={expense} onView={() => {}} />
              ))}
            </div>
          ) : (
            <EmptyState type="expenses" onCreateClick={() => navigate('/finance/expenses/new')} />
          )
        )}
      </div>
    </div>
  );
};

export default FinanceCockpit;
