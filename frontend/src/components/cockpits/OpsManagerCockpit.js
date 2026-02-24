// LabelOS V3 - Ops Manager Cockpit
// Deadlines, task board, logistics, production
// NON-DESTRUCTIVE: New UI layer

import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../Auth';
import { 
  Clock, CheckSquare, AlertTriangle, Calendar, 
  ArrowRight, Flag, Truck, ListTodo, Target
} from 'lucide-react';
import { RiskAlerts } from '../workflow/RiskAlerts';
import { CockpitAssistantV2 } from './CockpitAssistantV2';
import MusicNewsWidget from '../dashboard/MusicNewsWidget';
import './CockpitAssistantV2.css';
import './CockpitStyles.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

// Task priority badge
const PriorityBadge = ({ priority }) => {
  const colors = { high: 'red', medium: 'orange', low: 'blue' };
  return <span className={`priority-badge ${colors[priority] || 'gray'}`}>{priority}</span>;
};

// Task card
const TaskCard = ({ task, onClick }) => (
  <div className="task-card" onClick={onClick}>
    <div className="task-header">
      <PriorityBadge priority={task.priority} />
      <span className={`task-status ${task.status?.toLowerCase()}`}>{task.status}</span>
    </div>
    <h4>{task.title}</h4>
    <div className="task-meta">
      {task.due_date && (
        <span className="task-due">
          <Clock size={12} /> {new Date(task.due_date).toLocaleDateString('fr-FR')}
        </span>
      )}
      {task.assignee && <span className="task-assignee">{task.assignee}</span>}
    </div>
  </div>
);

// Deadline item
const DeadlineItem = ({ item }) => {
  const isOverdue = new Date(item.date) < new Date();
  return (
    <div className={`deadline-item ${isOverdue ? 'overdue' : ''}`}>
      <div className="deadline-date">
        <span className="day">{new Date(item.date).getDate()}</span>
        <span className="month">{new Date(item.date).toLocaleDateString('fr-FR', { month: 'short' })}</span>
      </div>
      <div className="deadline-content">
        <h4>{item.title}</h4>
        <p>{item.description}</p>
      </div>
      {isOverdue && <AlertTriangle size={18} className="overdue-icon" />}
    </div>
  );
};

export const OpsManagerCockpit = ({ user }) => {
  const navigate = useNavigate();
  const { token } = useAuth();
  const [tasks, setTasks] = useState([]);
  const [deadlines, setDeadlines] = useState([]);
  const [stats, setStats] = useState({
    totalTasks: 0,
    completed: 0,
    inProgress: 0,
    overdue: 0
  });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      if (!token) return;
      
      try {
        // Fetch tasks
        const tasksRes = await fetch(`${API_URL}/api/pms/tasks`, {
          headers: { 'Authorization': `Bearer ${token}` }
        });

        if (tasksRes.ok) {
          const data = await tasksRes.json();
          const tasksList = data.tasks || [];
          setTasks(tasksList.slice(0, 8));

          // Calculate stats
          const now = new Date();
          setStats({
            totalTasks: tasksList.length,
            completed: tasksList.filter(t => t.status === 'COMPLETED').length,
            inProgress: tasksList.filter(t => t.status === 'IN_PROGRESS').length,
            overdue: tasksList.filter(t => t.due_date && new Date(t.due_date) < now && t.status !== 'COMPLETED').length
          });

          // Extract upcoming deadlines
          const upcoming = tasksList
            .filter(t => t.due_date && new Date(t.due_date) >= now)
            .sort((a, b) => new Date(a.due_date) - new Date(b.due_date))
            .slice(0, 5)
            .map(t => ({
              id: t.id,
              title: t.title,
              date: t.due_date,
              description: t.description || 'Tâche à compléter'
            }));
          setDeadlines(upcoming);
        }
      } catch (err) {
        console.error('Failed to fetch ops data:', err);
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, [token]);

  return (
    <div className="cockpit ops-manager" data-testid="ops-manager-cockpit">
      {/* Header */}
      <header className="cockpit-header">
        <div className="header-left">
          <h1>Cockpit Opérations</h1>
          <p>Gestion des tâches, délais et production</p>
        </div>
        <div className="header-right">
          <button className="btn-primary-sm" onClick={() => navigate('/pms?tab=tasks')}>
            <ListTodo size={18} /> Nouvelle Tâche
          </button>
        </div>
      </header>

      {/* Today Widget - Assistant Ops V2 */}
      <CockpitAssistantV2 />

      {/* Stats Row */}
      <section className="stats-row">
        <div className="stat-card blue">
          <Target size={20} />
          <div className="stat-content">
            <span className="stat-value">{stats.totalTasks}</span>
            <span className="stat-label">Total Tâches</span>
          </div>
        </div>
        <div className="stat-card green">
          <CheckSquare size={20} />
          <div className="stat-content">
            <span className="stat-value">{stats.completed}</span>
            <span className="stat-label">Terminées</span>
          </div>
        </div>
        <div className="stat-card orange">
          <Clock size={20} />
          <div className="stat-content">
            <span className="stat-value">{stats.inProgress}</span>
            <span className="stat-label">En cours</span>
          </div>
        </div>
        <div className="stat-card red">
          <AlertTriangle size={20} />
          <div className="stat-content">
            <span className="stat-value">{stats.overdue}</span>
            <span className="stat-label">En retard</span>
          </div>
        </div>
      </section>

      {/* Risk Alerts Section */}
      <section className="cockpit-section full-width" style={{ marginBottom: '1.5rem' }}>
        <RiskAlerts daysAhead={14} compact={false} />
      </section>

      {/* Main Grid */}
      <div className="cockpit-grid two-col">
        {/* Task Board */}
        <section className="cockpit-section">
          <div className="section-header">
            <h2>Mes Tâches</h2>
            <button className="link-btn" onClick={() => navigate('/pms')}>
              Voir tout <ArrowRight size={14} />
            </button>
          </div>
          <div className="tasks-grid">
            {tasks.length === 0 ? (
              <div className="empty-state">
                <ListTodo size={32} />
                <p>Aucune tâche</p>
              </div>
            ) : (
              tasks.map(task => (
                <TaskCard 
                  key={task.id} 
                  task={task} 
                  onClick={() => navigate(`/pms`)}
                />
              ))
            )}
          </div>
        </section>

        {/* Deadlines */}
        <section className="cockpit-section">
          <div className="section-header">
            <h2>Prochaines Échéances</h2>
            <button className="link-btn" onClick={() => navigate('/pms/planning')}>
              Planning <ArrowRight size={14} />
            </button>
          </div>
          <div className="deadlines-list">
            {deadlines.length === 0 ? (
              <p className="no-items">Aucune échéance à venir</p>
            ) : (
              deadlines.map(item => (
                <DeadlineItem key={item.id} item={item} />
              ))
            )}
          </div>

          {/* Quick Links */}
          <h2 style={{ marginTop: '1.5rem' }}>Accès Rapide</h2>
          <div className="quick-links compact">
            <button onClick={() => navigate('/pms')} className="quick-link">
              <Clock size={18} /> En cours ({stats.inProgress})
            </button>
            <button onClick={() => navigate('/pms')} className="quick-link alert">
              <AlertTriangle size={18} /> En retard ({stats.overdue})
            </button>
          </div>
        </section>
      </div>

      {/* Music Industry News */}
      <section className="cockpit-section full-width" style={{ marginTop: '1.5rem' }}>
        <MusicNewsWidget maxItems={6} compact />
      </section>
    </div>
  );
};

export default OpsManagerCockpit;
