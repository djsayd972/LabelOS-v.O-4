// PMS Dashboard Component for LabelOS
// Phase PMS: Task System, Alerts, Planning, Dashboard
import React, { useState, useEffect, useCallback } from "react";
import axios from "axios";
import {
  LayoutDashboard, ListTodo, Bell, Calendar, Users,
  Plus, RefreshCw, Check, AlertTriangle, AlertCircle, Info,
  ChevronRight, ChevronDown, ChevronLeft, Clock, Flag, Search, Filter,
  Edit, Trash2, X, User, Link as LinkIcon, MoreVertical,
  CheckCircle2, Circle, Pause, Lock
} from "lucide-react";
import "./PMSDashboard.css";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

// Helper to get auth headers
const getAuthHeaders = () => {
  const token = localStorage.getItem("labelos_token") || sessionStorage.getItem("labelos_token");
  return { Authorization: `Bearer ${token}` };
};

// Helper for date formatting
const formatDate = (dateStr) => {
  if (!dateStr) return "-";
  const date = new Date(dateStr);
  return date.toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" });
};

const formatRelativeDate = (dateStr) => {
  if (!dateStr) return "-";
  const date = new Date(dateStr);
  const now = new Date();
  const diff = Math.floor((date - now) / (1000 * 60 * 60 * 24));
  if (diff === 0) return "Today";
  if (diff === 1) return "Tomorrow";
  if (diff === -1) return "Yesterday";
  if (diff > 1 && diff <= 7) return `In ${diff} days`;
  if (diff < -1 && diff >= -7) return `${Math.abs(diff)} days ago`;
  return formatDate(dateStr);
};

// Priority badge component
const PriorityBadge = ({ priority }) => {
  const colors = {
    critical: "bg-red-500",
    high: "bg-orange-500",
    medium: "bg-yellow-500",
    low: "bg-green-500"
  };
  return (
    <span className={`priority-badge ${colors[priority] || "bg-gray-500"}`} data-testid={`priority-${priority}`}>
      <Flag size={10} />
      {priority}
    </span>
  );
};

// Status badge component
const StatusBadge = ({ status }) => {
  const statusConfig = {
    todo: { icon: Circle, color: "status-todo", label: "To Do" },
    in_progress: { icon: Clock, color: "status-progress", label: "In Progress" },
    blocked: { icon: Lock, color: "status-blocked", label: "Blocked" },
    done: { icon: CheckCircle2, color: "status-done", label: "Done" }
  };
  const config = statusConfig[status] || statusConfig.todo;
  const Icon = config.icon;
  return (
    <span className={`status-badge ${config.color}`} data-testid={`status-${status}`}>
      <Icon size={12} />
      {config.label}
    </span>
  );
};

// Alert severity badge
const SeverityBadge = ({ severity }) => {
  const config = {
    critical: { icon: AlertCircle, color: "severity-critical" },
    warning: { icon: AlertTriangle, color: "severity-warning" },
    info: { icon: Info, color: "severity-info" }
  };
  const sev = config[severity] || config.info;
  const Icon = sev.icon;
  return (
    <span className={`severity-badge ${sev.color}`} data-testid={`severity-${severity}`}>
      <Icon size={12} />
      {severity}
    </span>
  );
};

// ============== TASK MODAL ==============
const TaskModal = ({ task, members, onClose, onSave }) => {
  const [formData, setFormData] = useState({
    title: task?.title || "",
    description: task?.description || "",
    priority: task?.priority || "medium",
    status: task?.status || "todo",
    deadline: task?.deadline || "",
    assigned_to: task?.assigned_to || "",
    linked_entity_type: task?.linked_entity_type || "",
    linked_entity_id: task?.linked_entity_id || "",
    tags: task?.tags?.join(", ") || ""
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  
  const isEdit = !!task?.id;
  
  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!formData.title.trim()) {
      setError("Title is required");
      return;
    }
    
    setLoading(true);
    setError(null);
    
    try {
      const payload = {
        ...formData,
        tags: formData.tags ? formData.tags.split(",").map(t => t.trim()).filter(Boolean) : [],
        linked_entity_type: formData.linked_entity_type || null,
        linked_entity_id: formData.linked_entity_id || null,
        assigned_to: formData.assigned_to || null,
        deadline: formData.deadline || null
      };
      
      if (isEdit) {
        await axios.patch(`${API}/pms/tasks/${task.id}`, payload, { headers: getAuthHeaders() });
      } else {
        await axios.post(`${API}/pms/tasks`, payload, { headers: getAuthHeaders() });
      }
      onSave();
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to save task");
    } finally {
      setLoading(false);
    }
  };
  
  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content task-modal" onClick={e => e.stopPropagation()} data-testid="task-modal">
        <div className="modal-header">
          <h2>{isEdit ? "Edit Task" : "Create Task"}</h2>
          <button className="close-btn" onClick={onClose} data-testid="close-task-modal">
            <X size={20} />
          </button>
        </div>
        
        <form onSubmit={handleSubmit} className="modal-form">
          {error && <div className="error-message" data-testid="task-error">{error}</div>}
          
          <div className="form-group">
            <label>Title *</label>
            <input
              type="text"
              value={formData.title}
              onChange={e => setFormData({ ...formData, title: e.target.value })}
              placeholder="Task title"
              data-testid="task-title-input"
            />
          </div>
          
          <div className="form-group">
            <label>Description</label>
            <textarea
              value={formData.description}
              onChange={e => setFormData({ ...formData, description: e.target.value })}
              placeholder="Task description"
              rows={3}
              data-testid="task-description-input"
            />
          </div>
          
          <div className="form-row">
            <div className="form-group">
              <label>Priority</label>
              <select
                value={formData.priority}
                onChange={e => setFormData({ ...formData, priority: e.target.value })}
                data-testid="task-priority-select"
              >
                <option value="low">Low</option>
                <option value="medium">Medium</option>
                <option value="high">High</option>
                <option value="critical">Critical</option>
              </select>
            </div>
            
            {isEdit && (
              <div className="form-group">
                <label>Status</label>
                <select
                  value={formData.status}
                  onChange={e => setFormData({ ...formData, status: e.target.value })}
                  data-testid="task-status-select"
                >
                  <option value="todo">To Do</option>
                  <option value="in_progress">In Progress</option>
                  <option value="blocked">Blocked</option>
                  <option value="done">Done</option>
                </select>
              </div>
            )}
          </div>
          
          <div className="form-row">
            <div className="form-group">
              <label>Deadline</label>
              <input
                type="date"
                value={formData.deadline}
                onChange={e => setFormData({ ...formData, deadline: e.target.value })}
                data-testid="task-deadline-input"
              />
            </div>
            
            <div className="form-group">
              <label>Assign To</label>
              <select
                value={formData.assigned_to}
                onChange={e => setFormData({ ...formData, assigned_to: e.target.value })}
                data-testid="task-assignee-select"
              >
                <option value="">Unassigned</option>
                {members.map(m => (
                  <option key={m.id} value={m.id}>{m.name || m.email}</option>
                ))}
              </select>
            </div>
          </div>
          
          <div className="form-row">
            <div className="form-group">
              <label>Linked Entity Type</label>
              <select
                value={formData.linked_entity_type}
                onChange={e => setFormData({ ...formData, linked_entity_type: e.target.value })}
                data-testid="task-entity-type-select"
              >
                <option value="">None</option>
                <option value="release">Release</option>
                <option value="track">Track</option>
                <option value="artist">Artist</option>
                <option value="document">Document</option>
                <option value="project">Project</option>
              </select>
            </div>
            
            {formData.linked_entity_type && (
              <div className="form-group">
                <label>Entity ID</label>
                <input
                  type="text"
                  value={formData.linked_entity_id}
                  onChange={e => setFormData({ ...formData, linked_entity_id: e.target.value })}
                  placeholder="Entity ID"
                  data-testid="task-entity-id-input"
                />
              </div>
            )}
          </div>
          
          <div className="form-group">
            <label>Tags (comma separated)</label>
            <input
              type="text"
              value={formData.tags}
              onChange={e => setFormData({ ...formData, tags: e.target.value })}
              placeholder="e.g., urgent, promo, follow-up"
              data-testid="task-tags-input"
            />
          </div>
          
          <div className="modal-actions">
            <button type="button" className="btn-cancel" onClick={onClose}>Cancel</button>
            <button type="submit" className="btn-primary" disabled={loading} data-testid="save-task-btn">
              {loading ? "Saving..." : isEdit ? "Update Task" : "Create Task"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

// ============== TASKS PAGE ==============
const TasksPage = () => {
  const [tasks, setTasks] = useState([]);
  const [members, setMembers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [selectedTask, setSelectedTask] = useState(null);
  const [filters, setFilters] = useState({ status: "", priority: "", search: "" });
  
  const fetchTasks = useCallback(async () => {
    try {
      const params = new URLSearchParams();
      if (filters.status) params.append("status", filters.status);
      if (filters.priority) params.append("priority", filters.priority);
      
      const [tasksRes, membersRes] = await Promise.all([
        axios.get(`${API}/pms/tasks?${params}`, { headers: getAuthHeaders() }),
        axios.get(`${API}/pms/members`, { headers: getAuthHeaders() })
      ]);
      setTasks(tasksRes.data);
      setMembers(membersRes.data.members || []);
    } catch (err) {
      console.error("Failed to fetch tasks:", err);
    } finally {
      setLoading(false);
    }
  }, [filters.status, filters.priority]);
  
  useEffect(() => {
    fetchTasks();
  }, [fetchTasks]);
  
  const handleDelete = async (taskId) => {
    if (!window.confirm("Delete this task?")) return;
    try {
      await axios.delete(`${API}/pms/tasks/${taskId}`, { headers: getAuthHeaders() });
      fetchTasks();
    } catch (err) {
      alert(err.response?.data?.detail || "Failed to delete task");
    }
  };
  
  const handleQuickStatus = async (task, newStatus) => {
    try {
      await axios.patch(`${API}/pms/tasks/${task.id}`, { status: newStatus }, { headers: getAuthHeaders() });
      fetchTasks();
    } catch (err) {
      console.error("Failed to update status:", err);
    }
  };
  
  const filteredTasks = tasks.filter(t => {
    if (filters.search && !t.title.toLowerCase().includes(filters.search.toLowerCase())) return false;
    return true;
  });
  
  const today = new Date().toISOString().split("T")[0];
  
  return (
    <div className="tasks-page" data-testid="tasks-page">
      <div className="page-header">
        <div className="header-left">
          <ListTodo size={24} />
          <h1>Tasks</h1>
          <span className="count-badge">{tasks.length}</span>
        </div>
        <div className="header-actions">
          <button className="btn-refresh" onClick={fetchTasks} data-testid="refresh-tasks-btn">
            <RefreshCw size={16} />
          </button>
          <button className="btn-primary" onClick={() => { setSelectedTask(null); setShowModal(true); }} data-testid="create-task-btn">
            <Plus size={16} />
            New Task
          </button>
        </div>
      </div>
      
      <div className="filters-bar">
        <div className="search-input">
          <Search size={16} />
          <input
            type="text"
            placeholder="Search tasks..."
            value={filters.search}
            onChange={e => setFilters({ ...filters, search: e.target.value })}
            data-testid="tasks-search-input"
          />
        </div>
        <select
          value={filters.status}
          onChange={e => setFilters({ ...filters, status: e.target.value })}
          data-testid="tasks-status-filter"
        >
          <option value="">All Status</option>
          <option value="todo">To Do</option>
          <option value="in_progress">In Progress</option>
          <option value="blocked">Blocked</option>
          <option value="done">Done</option>
        </select>
        <select
          value={filters.priority}
          onChange={e => setFilters({ ...filters, priority: e.target.value })}
          data-testid="tasks-priority-filter"
        >
          <option value="">All Priority</option>
          <option value="critical">Critical</option>
          <option value="high">High</option>
          <option value="medium">Medium</option>
          <option value="low">Low</option>
        </select>
      </div>
      
      {loading ? (
        <div className="loading-state">Loading tasks...</div>
      ) : filteredTasks.length === 0 ? (
        <div className="empty-state" data-testid="tasks-empty">
          <ListTodo size={48} />
          <h3>No tasks found</h3>
          <p>Create your first task to get started</p>
          <button className="btn-primary" onClick={() => { setSelectedTask(null); setShowModal(true); }}>
            <Plus size={16} /> Create Task
          </button>
        </div>
      ) : (
        <div className="tasks-list">
          {filteredTasks.map(task => {
            const isOverdue = task.deadline && task.deadline < today && task.status !== "done";
            return (
              <div 
                key={task.id} 
                className={`task-card ${isOverdue ? "overdue" : ""}`} 
                data-testid={`task-${task.id}`}
              >
                <div className="task-main">
                  <div className="task-checkbox">
                    <button
                      className={`check-btn ${task.status === "done" ? "checked" : ""}`}
                      onClick={() => handleQuickStatus(task, task.status === "done" ? "todo" : "done")}
                      data-testid={`task-check-${task.id}`}
                    >
                      {task.status === "done" ? <CheckCircle2 size={20} /> : <Circle size={20} />}
                    </button>
                  </div>
                  <div className="task-content">
                    <div className="task-title">{task.title}</div>
                    {task.description && <div className="task-desc">{task.description}</div>}
                    <div className="task-meta">
                      <PriorityBadge priority={task.priority} />
                      <StatusBadge status={task.status} />
                      {task.deadline && (
                        <span className={`deadline ${isOverdue ? "overdue" : ""}`}>
                          <Clock size={12} />
                          {formatRelativeDate(task.deadline)}
                        </span>
                      )}
                      {task.assigned_to_name && (
                        <span className="assignee">
                          <User size={12} />
                          {task.assigned_to_name}
                        </span>
                      )}
                      {task.linked_entity_type && (
                        <span className="linked">
                          <LinkIcon size={12} />
                          {task.linked_entity_type}
                        </span>
                      )}
                    </div>
                  </div>
                </div>
                <div className="task-actions">
                  <button className="action-btn" onClick={() => { setSelectedTask(task); setShowModal(true); }} data-testid={`edit-task-${task.id}`}>
                    <Edit size={16} />
                  </button>
                  <button className="action-btn delete" onClick={() => handleDelete(task.id)} data-testid={`delete-task-${task.id}`}>
                    <Trash2 size={16} />
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}
      
      {showModal && (
        <TaskModal
          task={selectedTask}
          members={members}
          onClose={() => { setShowModal(false); setSelectedTask(null); }}
          onSave={() => { setShowModal(false); setSelectedTask(null); fetchTasks(); }}
        />
      )}
    </div>
  );
};

// ============== ALERTS PAGE ==============
const AlertsPage = () => {
  const [alerts, setAlerts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({ severity: "", unread: false });
  
  const fetchAlerts = useCallback(async () => {
    try {
      const params = new URLSearchParams();
      if (filters.severity) params.append("severity", filters.severity);
      if (filters.unread) params.append("unread_only", "true");
      
      const res = await axios.get(`${API}/pms/alerts?${params}`, { headers: getAuthHeaders() });
      setAlerts(res.data);
    } catch (err) {
      console.error("Failed to fetch alerts:", err);
    } finally {
      setLoading(false);
    }
  }, [filters.severity, filters.unread]);
  
  useEffect(() => {
    fetchAlerts();
  }, [fetchAlerts]);
  
  const handleAcknowledge = async (alertId) => {
    try {
      await axios.patch(`${API}/pms/alerts/${alertId}/read`, {}, { headers: getAuthHeaders() });
      fetchAlerts();
    } catch (err) {
      console.error("Failed to acknowledge alert:", err);
    }
  };
  
  const handleMarkAllRead = async () => {
    try {
      await axios.post(`${API}/pms/alerts/mark-all-read`, {}, { headers: getAuthHeaders() });
      fetchAlerts();
    } catch (err) {
      console.error("Failed to mark all read:", err);
    }
  };
  
  const handleRefreshAlerts = async () => {
    try {
      await axios.post(`${API}/pms/alerts/refresh`, {}, { headers: getAuthHeaders() });
      fetchAlerts();
    } catch (err) {
      console.error("Failed to refresh alerts:", err);
    }
  };
  
  const unreadCount = alerts.filter(a => !a.read_status).length;
  
  return (
    <div className="alerts-page" data-testid="alerts-page">
      <div className="page-header">
        <div className="header-left">
          <Bell size={24} />
          <h1>Alerts</h1>
          {unreadCount > 0 && <span className="count-badge alert">{unreadCount}</span>}
        </div>
        <div className="header-actions">
          <button className="btn-secondary" onClick={handleRefreshAlerts} data-testid="refresh-alerts-btn">
            <RefreshCw size={16} />
            Check for Alerts
          </button>
          {unreadCount > 0 && (
            <button className="btn-secondary" onClick={handleMarkAllRead} data-testid="mark-all-read-btn">
              <Check size={16} />
              Mark All Read
            </button>
          )}
        </div>
      </div>
      
      <div className="filters-bar">
        <select
          value={filters.severity}
          onChange={e => setFilters({ ...filters, severity: e.target.value })}
          data-testid="alerts-severity-filter"
        >
          <option value="">All Severity</option>
          <option value="critical">Critical</option>
          <option value="warning">Warning</option>
          <option value="info">Info</option>
        </select>
        <label className="checkbox-label">
          <input
            type="checkbox"
            checked={filters.unread}
            onChange={e => setFilters({ ...filters, unread: e.target.checked })}
            data-testid="alerts-unread-filter"
          />
          Unread only
        </label>
      </div>
      
      {loading ? (
        <div className="loading-state">Loading alerts...</div>
      ) : alerts.length === 0 ? (
        <div className="empty-state" data-testid="alerts-empty">
          <Bell size={48} />
          <h3>No alerts</h3>
          <p>All clear! No alerts at the moment.</p>
        </div>
      ) : (
        <div className="alerts-list">
          {alerts.map(alert => (
            <div 
              key={alert.id} 
              className={`alert-card ${alert.read_status ? "read" : "unread"}`}
              data-testid={`alert-${alert.id}`}
            >
              <div className="alert-icon">
                {alert.severity === "critical" ? <AlertCircle size={24} /> :
                 alert.severity === "warning" ? <AlertTriangle size={24} /> : <Info size={24} />}
              </div>
              <div className="alert-content">
                <div className="alert-header">
                  <span className="alert-type">{alert.type.replace(/_/g, " ")}</span>
                  <SeverityBadge severity={alert.severity} />
                  <span className="alert-time">{formatDate(alert.created_at)}</span>
                </div>
                <div className="alert-message">{alert.message}</div>
                {alert.linked_entity_type && (
                  <div className="alert-link">
                    <LinkIcon size={12} />
                    {alert.linked_entity_type}: {alert.linked_entity_id}
                  </div>
                )}
              </div>
              {!alert.read_status && (
                <button 
                  className="acknowledge-btn" 
                  onClick={() => handleAcknowledge(alert.id)}
                  data-testid={`ack-alert-${alert.id}`}
                >
                  <Check size={16} />
                </button>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

// ============== PLANNING PAGE (Calendar) ==============
const PlanningPage = () => {
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [currentDate, setCurrentDate] = useState(new Date());
  const [view, setView] = useState("month"); // month or list
  
  const year = currentDate.getFullYear();
  const month = currentDate.getMonth();
  
  const fetchEvents = useCallback(async () => {
    setLoading(true);
    try {
      const startDate = new Date(year, month, 1).toISOString().split("T")[0];
      const endDate = new Date(year, month + 1, 0).toISOString().split("T")[0];
      
      const res = await axios.get(`${API}/pms/calendar?start_date=${startDate}&end_date=${endDate}`, { headers: getAuthHeaders() });
      setEvents(res.data.events || []);
    } catch (err) {
      console.error("Failed to fetch calendar:", err);
    } finally {
      setLoading(false);
    }
  }, [year, month]);
  
  useEffect(() => {
    fetchEvents();
  }, [fetchEvents]);
  
  const goToPrevMonth = () => setCurrentDate(new Date(year, month - 1, 1));
  const goToNextMonth = () => setCurrentDate(new Date(year, month + 1, 1));
  const goToToday = () => setCurrentDate(new Date());
  
  const monthName = currentDate.toLocaleString("default", { month: "long", year: "numeric" });
  
  // Generate calendar grid
  const generateCalendarGrid = () => {
    const firstDay = new Date(year, month, 1).getDay();
    const daysInMonth = new Date(year, month + 1, 0).getDate();
    const weeks = [];
    let days = [];
    
    // Empty cells before first day
    for (let i = 0; i < firstDay; i++) {
      days.push(null);
    }
    
    // Days of month
    for (let day = 1; day <= daysInMonth; day++) {
      days.push(day);
      if (days.length === 7) {
        weeks.push(days);
        days = [];
      }
    }
    
    // Fill remaining cells
    while (days.length > 0 && days.length < 7) {
      days.push(null);
    }
    if (days.length > 0) weeks.push(days);
    
    return weeks;
  };
  
  const getEventsForDay = (day) => {
    if (!day) return [];
    const dateStr = `${year}-${String(month + 1).padStart(2, "0")}-${String(day).padStart(2, "0")}`;
    return events.filter(e => e.start_date === dateStr);
  };
  
  const today = new Date();
  const isToday = (day) => day && year === today.getFullYear() && month === today.getMonth() && day === today.getDate();
  
  const weeks = generateCalendarGrid();
  const dayNames = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
  
  return (
    <div className="planning-page" data-testid="planning-page">
      <div className="page-header">
        <div className="header-left">
          <Calendar size={24} />
          <h1>Planning</h1>
        </div>
        <div className="header-actions">
          <div className="view-toggle">
            <button 
              className={view === "month" ? "active" : ""} 
              onClick={() => setView("month")}
              data-testid="view-month-btn"
            >
              Month
            </button>
            <button 
              className={view === "list" ? "active" : ""} 
              onClick={() => setView("list")}
              data-testid="view-list-btn"
            >
              List
            </button>
          </div>
          <button className="btn-secondary" onClick={goToToday} data-testid="today-btn">Today</button>
        </div>
      </div>
      
      <div className="calendar-navigation">
        <button onClick={goToPrevMonth} data-testid="prev-month-btn">
          <ChevronLeft size={20} />
        </button>
        <h2 className="month-title">{monthName}</h2>
        <button onClick={goToNextMonth} data-testid="next-month-btn">
          <ChevronRight size={20} />
        </button>
      </div>
      
      {loading ? (
        <div className="loading-state">Loading calendar...</div>
      ) : view === "month" ? (
        <div className="calendar-grid">
          <div className="calendar-header">
            {dayNames.map(d => <div key={d} className="day-name">{d}</div>)}
          </div>
          <div className="calendar-body">
            {weeks.map((week, wi) => (
              <div key={wi} className="calendar-week">
                {week.map((day, di) => {
                  const dayEvents = getEventsForDay(day);
                  return (
                    <div 
                      key={di} 
                      className={`calendar-day ${day ? "" : "empty"} ${isToday(day) ? "today" : ""}`}
                      data-testid={day ? `day-${day}` : undefined}
                    >
                      {day && (
                        <>
                          <span className="day-number">{day}</span>
                          <div className="day-events">
                            {dayEvents.slice(0, 3).map((evt, ei) => (
                              <div 
                                key={ei} 
                                className={`event-dot ${evt.type}`}
                                style={{ backgroundColor: evt.color }}
                                title={evt.title}
                              >
                                {evt.title.substring(0, 15)}{evt.title.length > 15 ? "..." : ""}
                              </div>
                            ))}
                            {dayEvents.length > 3 && (
                              <span className="more-events">+{dayEvents.length - 3} more</span>
                            )}
                          </div>
                        </>
                      )}
                    </div>
                  );
                })}
              </div>
            ))}
          </div>
        </div>
      ) : (
        <div className="events-list">
          {events.length === 0 ? (
            <div className="empty-state">
              <Calendar size={48} />
              <h3>No events this month</h3>
              <p>Tasks with deadlines and releases will appear here</p>
            </div>
          ) : (
            events.map(evt => (
              <div key={evt.id} className="event-card" style={{ borderLeftColor: evt.color }} data-testid={`event-${evt.id}`}>
                <div className="event-date">{formatDate(evt.start_date)}</div>
                <div className="event-info">
                  <div className="event-title">{evt.title}</div>
                  <div className="event-meta">
                    <span className={`event-type ${evt.type}`}>{evt.type}</span>
                    {evt.status && <span className="event-status">{evt.status}</span>}
                    {evt.priority && <span className="event-priority">{evt.priority}</span>}
                  </div>
                </div>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
};

// ============== MAIN PMS DASHBOARD ==============
export const PMSDashboardPage = () => {
  const [summary, setSummary] = useState(null);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState("dashboard");
  
  const fetchDashboard = useCallback(async () => {
    try {
      const [summaryRes, statsRes] = await Promise.all([
        axios.get(`${API}/pms/summary`, { headers: getAuthHeaders() }),
        axios.get(`${API}/pms/stats`, { headers: getAuthHeaders() })
      ]);
      setSummary(summaryRes.data);
      setStats(statsRes.data);
    } catch (err) {
      console.error("Failed to fetch PMS dashboard:", err);
    } finally {
      setLoading(false);
    }
  }, []);
  
  useEffect(() => {
    fetchDashboard();
    // Refresh every 60 seconds
    const interval = setInterval(fetchDashboard, 60000);
    return () => clearInterval(interval);
  }, [fetchDashboard]);
  
  const renderDashboard = () => {
    if (loading || !summary || !stats) {
      return <div className="loading-state">Chargement du tableau de bord PMS...</div>;
    }
    
    return (
      <div className="pms-overview" data-testid="pms-overview">
        {/* Stats Cards */}
        <div className="stats-grid">
          <div className="stat-card" data-testid="stat-tasks">
            <div className="stat-icon tasks">
              <ListTodo size={24} />
            </div>
            <div className="stat-info">
              <span className="stat-value">{stats.tasks.total}</span>
              <span className="stat-label">Total Tâches</span>
            </div>
            <div className="stat-breakdown">
              <span className="breakdown-item todo">{stats.tasks.by_status.todo} À faire</span>
              <span className="breakdown-item progress">{stats.tasks.by_status.in_progress} En cours</span>
              {stats.tasks.overdue > 0 && (
                <span className="breakdown-item overdue">{stats.tasks.overdue} En retard</span>
              )}
            </div>
          </div>
          
          <div className="stat-card" data-testid="stat-alerts">
            <div className="stat-icon alerts">
              <Bell size={24} />
            </div>
            <div className="stat-info">
              <span className="stat-value">{stats.alerts.unread}</span>
              <span className="stat-label">Alertes non lues</span>
            </div>
            <div className="stat-breakdown">
              {stats.alerts.by_severity.critical > 0 && (
                <span className="breakdown-item critical">{stats.alerts.by_severity.critical} Critique</span>
              )}
              {stats.alerts.by_severity.warning > 0 && (
                <span className="breakdown-item warning">{stats.alerts.by_severity.warning} Avertissement</span>
              )}
            </div>
          </div>
          
          <div className="stat-card" data-testid="stat-releases">
            <div className="stat-icon releases">
              <LayoutDashboard size={24} />
            </div>
            <div className="stat-info">
              <span className="stat-value">{stats.releases.total}</span>
              <span className="stat-label">Releases</span>
            </div>
            <div className="stat-breakdown">
              <span className="breakdown-item draft">{stats.releases.by_status.DRAFT} Brouillon</span>
              <span className="breakdown-item ready">{stats.releases.by_status.READY} Prêt</span>
              <span className="breakdown-item live">{stats.releases.by_status.LIVE} En ligne</span>
            </div>
          </div>
        </div>
        
        {/* Release Pipeline */}
        <div className="section pipeline-section">
          <h3>Pipeline des Releases</h3>
          <div className="pipeline">
            {Object.entries(summary.releases_pipeline).map(([status, count]) => (
              <div key={status} className={`pipeline-stage ${status.toLowerCase()}`} data-testid={`pipeline-${status}`}>
                <span className="stage-count">{count}</span>
                <span className="stage-label">{status}</span>
              </div>
            ))}
          </div>
        </div>
        
        {/* Two Column Layout */}
        <div className="two-column">
          {/* Critical Tasks */}
          <div className="section" data-testid="critical-tasks-section">
            <h3>
              <AlertTriangle size={18} />
              Critical Tasks
            </h3>
            {summary.critical_tasks.length === 0 ? (
              <div className="empty-mini">No critical tasks</div>
            ) : (
              <div className="mini-list">
                {summary.critical_tasks.slice(0, 5).map(task => (
                  <div key={task.id} className="mini-item" data-testid={`critical-task-${task.id}`}>
                    <PriorityBadge priority={task.priority} />
                    <span className="mini-title">{task.title}</span>
                    {task.deadline && <span className="mini-date">{formatRelativeDate(task.deadline)}</span>}
                  </div>
                ))}
              </div>
            )}
          </div>
          
          {/* Recent Alerts */}
          <div className="section" data-testid="recent-alerts-section">
            <h3>
              <Bell size={18} />
              Recent Alerts
            </h3>
            {summary.recent_alerts.length === 0 ? (
              <div className="empty-mini">No unread alerts</div>
            ) : (
              <div className="mini-list">
                {summary.recent_alerts.slice(0, 5).map(alert => (
                  <div key={alert.id} className="mini-item" data-testid={`recent-alert-${alert.id}`}>
                    <SeverityBadge severity={alert.severity} />
                    <span className="mini-title">{alert.message}</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
        
        {/* Upcoming Events */}
        <div className="section" data-testid="upcoming-events-section">
          <h3>
            <Calendar size={18} />
            Événements à venir (14 jours)
          </h3>
          {summary.upcoming_events.length === 0 ? (
            <div className="empty-mini">Aucun événement à venir</div>
          ) : (
            <div className="events-timeline">
              {summary.upcoming_events.map(event => (
                <div key={event.id} className="timeline-item" style={{ borderLeftColor: event.color_code || "#00E0C6" }} data-testid={`upcoming-event-${event.id}`}>
                  <span className="timeline-date">{formatDate(event.start_date)}</span>
                  <span className="timeline-title">{event.title}</span>
                  <span className="timeline-type">{event.event_type}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    );
  };
  
  return (
    <div className="pms-dashboard" data-testid="pms-dashboard">
      {/* Tab Navigation */}
      <div className="pms-tabs">
        <button
          className={`pms-tab ${activeTab === "dashboard" ? "active" : ""}`}
          onClick={() => setActiveTab("dashboard")}
          data-testid="tab-dashboard"
        >
          <LayoutDashboard size={18} />
          Tableau de bord
        </button>
        <button
          className={`pms-tab ${activeTab === "tasks" ? "active" : ""}`}
          onClick={() => setActiveTab("tasks")}
          data-testid="tab-tasks"
        >
          <ListTodo size={18} />
          Tâches
          {stats?.tasks.total > 0 && <span className="tab-count">{stats.tasks.total}</span>}
        </button>
        <button
          className={`pms-tab ${activeTab === "alerts" ? "active" : ""}`}
          onClick={() => setActiveTab("alerts")}
          data-testid="tab-alerts"
        >
          <Bell size={18} />
          Alertes
          {stats?.alerts.unread > 0 && <span className="tab-count alert">{stats.alerts.unread}</span>}
        </button>
        <button
          className={`pms-tab ${activeTab === "planning" ? "active" : ""}`}
          onClick={() => setActiveTab("planning")}
          data-testid="tab-planning"
        >
          <Calendar size={18} />
          Planning
        </button>
      </div>
      
      {/* Tab Content */}
      <div className="pms-content">
        {activeTab === "dashboard" && renderDashboard()}
        {activeTab === "tasks" && <TasksPage />}
        {activeTab === "alerts" && <AlertsPage />}
        {activeTab === "planning" && <PlanningPage />}
      </div>
    </div>
  );
};

export default PMSDashboardPage;
