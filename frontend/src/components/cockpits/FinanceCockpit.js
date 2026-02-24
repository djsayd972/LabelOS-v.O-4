// LabelOS V3 - Finance Cockpit
// Budgets, expenses, restricted finance docs
// NON-DESTRUCTIVE: New UI layer

import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../Auth';
import { CockpitAssistantV2 } from './CockpitAssistantV2';
import MusicNewsWidget from '../dashboard/MusicNewsWidget';
import './CockpitAssistantV2.css';
import { 
  DollarSign, TrendingUp, TrendingDown, FileText, 
  AlertCircle, Calendar, PieChart, ArrowRight, Lock
} from 'lucide-react';
import './CockpitStyles.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

// Budget card
const BudgetCard = ({ budget }) => {
  const percentUsed = budget.limit > 0 ? Math.round((budget.spent / budget.limit) * 100) : 0;
  const isOverBudget = percentUsed > 100;

  return (
    <div className={`budget-card ${isOverBudget ? 'over' : ''}`}>
      <div className="budget-header">
        <h4>{budget.name}</h4>
        <span className={`budget-percent ${isOverBudget ? 'danger' : percentUsed > 80 ? 'warning' : ''}`}>
          {percentUsed}%
        </span>
      </div>
      <div className="budget-bar">
        <div 
          className="budget-progress" 
          style={{ width: `${Math.min(percentUsed, 100)}%` }}
        />
      </div>
      <div className="budget-values">
        <span>Dépensé: €{budget.spent.toLocaleString()}</span>
        <span>Budget: €{budget.limit.toLocaleString()}</span>
      </div>
    </div>
  );
};

// Transaction item
const TransactionItem = ({ tx }) => (
  <div className="transaction-item">
    <div className={`tx-icon ${tx.type}`}>
      {tx.type === 'income' ? <TrendingUp size={16} /> : <TrendingDown size={16} />}
    </div>
    <div className="tx-details">
      <h4>{tx.description}</h4>
      <p>{tx.category}</p>
    </div>
    <div className={`tx-amount ${tx.type}`}>
      {tx.type === 'income' ? '+' : '-'}€{Math.abs(tx.amount).toLocaleString()}
    </div>
  </div>
);

// Finance document item
const FinanceDoc = ({ doc, onClick }) => (
  <div className="finance-doc" onClick={onClick}>
    <Lock size={16} className="doc-lock" />
    <FileText size={20} />
    <span>{doc.name}</span>
  </div>
);

export const FinanceCockpit = ({ user }) => {
  const navigate = useNavigate();
  const { token } = useAuth();
  const [budgets, setBudgets] = useState([]);
  const [transactions, setTransactions] = useState([]);
  const [docs, setDocs] = useState([]);
  const [summary, setSummary] = useState({
    totalBudget: 0,
    totalSpent: 0,
    income: 0,
    expenses: 0
  });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // Mock data for now
    setBudgets([
      { id: 1, name: 'Marketing', spent: 12500, limit: 20000 },
      { id: 2, name: 'Production', spent: 8000, limit: 15000 },
      { id: 3, name: 'Distribution', spent: 4500, limit: 5000 }
    ]);

    setSummary({
      totalBudget: 40000,
      totalSpent: 25000,
      income: 45000,
      expenses: 25000
    });

    setLoading(false);
  }, [token]);

  return (
    <div className="cockpit finance" data-testid="finance-cockpit">
      {/* Header */}
      <header className="cockpit-header">
        <div className="header-left">
          <h1>Cockpit Finance</h1>
          <p>Budgets, dépenses et documents financiers</p>
        </div>
        <div className="header-right">
          <span className="restricted-badge">
            <Lock size={14} /> Accès restreint
          </span>
        </div>
      </header>

      {/* Today Widget - Assistant Finance V2 */}
      <CockpitAssistantV2 />

      {/* Summary Stats */}
      <section className="finance-summary">
        <div className="summary-card income">
          <TrendingUp size={24} />
          <div>
            <span className="summary-value">€{summary.income.toLocaleString()}</span>
            <span className="summary-label">Revenus</span>
          </div>
        </div>
        <div className="summary-card expenses">
          <TrendingDown size={24} />
          <div>
            <span className="summary-value">€{summary.expenses.toLocaleString()}</span>
            <span className="summary-label">Dépenses</span>
          </div>
        </div>
        <div className="summary-card balance">
          <DollarSign size={24} />
          <div>
            <span className="summary-value">€{(summary.income - summary.expenses).toLocaleString()}</span>
            <span className="summary-label">Balance</span>
          </div>
        </div>
        <div className="summary-card budget">
          <PieChart size={24} />
          <div>
            <span className="summary-value">{Math.round((summary.totalSpent / summary.totalBudget) * 100)}%</span>
            <span className="summary-label">Budget utilisé</span>
          </div>
        </div>
      </section>

      {/* Main Grid */}
      <div className="cockpit-grid two-col">
        {/* Budgets */}
        <section className="cockpit-section">
          <div className="section-header">
            <h2>Budgets</h2>
            <button className="link-btn" onClick={() => navigate('/finance/budgets')}>
              Gérer <ArrowRight size={14} />
            </button>
          </div>
          <div className="budgets-list">
            {budgets.map(budget => (
              <BudgetCard key={budget.id} budget={budget} />
            ))}
          </div>
        </section>

        {/* Recent Transactions & Docs */}
        <section className="cockpit-section">
          <div className="section-header">
            <h2>Projets</h2>
            <button className="link-btn" onClick={() => navigate('/projects')}>
              Voir tout <ArrowRight size={14} />
            </button>
          </div>
          <div className="transactions-list">
            {transactions.length === 0 ? (
              <p className="no-items">Voir les projets pour le suivi budgétaire</p>
            ) : (
              transactions.map(tx => (
                <TransactionItem key={tx.id} tx={tx} />
              ))
            )}
          </div>

          {/* Restricted Docs */}
          <h2 style={{ marginTop: '1.5rem' }}>Documents Financiers</h2>
          <div className="finance-docs">
            {docs.length === 0 ? (
              <button className="link-btn" onClick={() => navigate('/legal-vault')}>
                Voir les documents <ArrowRight size={14} />
              </button>
            ) : (
              docs.map(doc => (
                <FinanceDoc key={doc.id} doc={doc} onClick={() => navigate(`/legal-vault`)} />
              ))
            )}
          </div>
        </section>
      </div>

      {/* Music Industry News */}
      <section className="cockpit-section full-width" style={{ marginTop: '1.5rem' }}>
        <MusicNewsWidget maxItems={4} compact />
      </section>
    </div>
  );
};

export default FinanceCockpit;
