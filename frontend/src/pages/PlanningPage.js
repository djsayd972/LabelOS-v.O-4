// LabelOS P0-2 - Planning Page
// Route: /pms/planning
// Calendar view for releases, tasks, milestones

import { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../components/Auth';
import { 
  Calendar, ChevronLeft, ChevronRight, Plus, X, Clock,
  Music, ListTodo, Flag, Filter, List, Grid
} from 'lucide-react';
import './PlanningPage.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

// Event type colors
const EVENT_COLORS = {
  release: '#00E0C6',
  task: '#3b82f6',
  milestone: '#a855f7',
  marketing: '#f59e0b',
  default: '#6b7280'
};

// Event type icons
const EVENT_ICONS = {
  release: Music,
  task: ListTodo,
  milestone: Flag,
  marketing: Calendar
};

// Event badge
const EventBadge = ({ event, onClick }) => {
  const Icon = EVENT_ICONS[event.type] || Calendar;
  const color = EVENT_COLORS[event.type] || EVENT_COLORS.default;
  
  return (
    <div 
      className="event-badge" 
      style={{ borderLeftColor: color }}
      onClick={() => onClick?.(event)}
      data-testid={`event-${event.id}`}
    >
      <Icon size={12} />
      <span className="event-title">{event.title}</span>
    </div>
  );
};

// Day cell in calendar
const DayCell = ({ date, events, isCurrentMonth, isToday, onEventClick, onAddClick }) => {
  const dayEvents = events.filter(e => {
    const eventDate = new Date(e.start_date || e.due_date);
    return eventDate.toDateString() === date.toDateString();
  });

  return (
    <div className={`day-cell ${!isCurrentMonth ? 'other-month' : ''} ${isToday ? 'today' : ''}`}>
      <div className="day-header">
        <span className="day-number">{date.getDate()}</span>
        {isCurrentMonth && (
          <button className="add-event-btn" onClick={() => onAddClick(date)}>
            <Plus size={12} />
          </button>
        )}
      </div>
      <div className="day-events">
        {dayEvents.slice(0, 3).map(event => (
          <EventBadge key={event.id} event={event} onClick={onEventClick} />
        ))}
        {dayEvents.length > 3 && (
          <span className="more-events">+{dayEvents.length - 3}</span>
        )}
      </div>
    </div>
  );
};

// Event modal
const EventModal = ({ event, onClose, onSave, onDelete, isNew }) => {
  const [formData, setFormData] = useState({
    title: event?.title || '',
    type: event?.type || 'task',
    start_date: event?.start_date?.split('T')[0] || new Date().toISOString().split('T')[0],
    end_date: event?.end_date?.split('T')[0] || '',
    description: event?.description || ''
  });

  const handleSubmit = (e) => {
    e.preventDefault();
    onSave(formData);
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="event-modal" onClick={e => e.stopPropagation()}>
        <div className="modal-header">
          <h3>{isNew ? 'Nouvel événement' : 'Modifier événement'}</h3>
          <button onClick={onClose}><X size={20} /></button>
        </div>
        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label>Titre</label>
            <input
              type="text"
              value={formData.title}
              onChange={e => setFormData({...formData, title: e.target.value})}
              required
              data-testid="event-title-input"
            />
          </div>
          <div className="form-group">
            <label>Type</label>
            <select 
              value={formData.type}
              onChange={e => setFormData({...formData, type: e.target.value})}
            >
              <option value="task">Tâche</option>
              <option value="release">Release</option>
              <option value="milestone">Milestone</option>
              <option value="marketing">Marketing</option>
            </select>
          </div>
          <div className="form-row">
            <div className="form-group">
              <label>Date début</label>
              <input
                type="date"
                value={formData.start_date}
                onChange={e => setFormData({...formData, start_date: e.target.value})}
                required
              />
            </div>
            <div className="form-group">
              <label>Date fin (optionnel)</label>
              <input
                type="date"
                value={formData.end_date}
                onChange={e => setFormData({...formData, end_date: e.target.value})}
              />
            </div>
          </div>
          <div className="form-group">
            <label>Description</label>
            <textarea
              value={formData.description}
              onChange={e => setFormData({...formData, description: e.target.value})}
              rows={3}
            />
          </div>
          <div className="modal-actions">
            {!isNew && (
              <button type="button" className="btn-delete" onClick={() => onDelete(event.id)}>
                Supprimer
              </button>
            )}
            <button type="button" className="btn-secondary" onClick={onClose}>
              Annuler
            </button>
            <button type="submit" className="btn-primary" data-testid="save-event-btn">
              {isNew ? 'Créer' : 'Enregistrer'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

// Main Planning Page
export const PlanningPage = () => {
  const navigate = useNavigate();
  const { token } = useAuth();
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [currentDate, setCurrentDate] = useState(new Date());
  const [view, setView] = useState('month'); // month | list
  const [filter, setFilter] = useState('all');
  const [selectedEvent, setSelectedEvent] = useState(null);
  const [showModal, setShowModal] = useState(false);
  const [newEventDate, setNewEventDate] = useState(null);

  // Fetch events
  const fetchEvents = useCallback(async () => {
    if (!token) return;
    setLoading(true);
    
    try {
      // Get planning events
      const planningRes = await fetch(`${API_URL}/api/pms/planning`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      
      let allEvents = [];
      
      if (planningRes.ok) {
        const planningData = await planningRes.json();
        allEvents = [...allEvents, ...(planningData || [])];
      }
      
      // Also get tasks with due dates
      const tasksRes = await fetch(`${API_URL}/api/pms/tasks`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      
      if (tasksRes.ok) {
        const tasksData = await tasksRes.json();
        const tasksWithDates = (tasksData.tasks || [])
          .filter(t => t.due_date)
          .map(t => ({
            id: `task-${t.id}`,
            title: t.title,
            type: 'task',
            start_date: t.due_date,
            description: t.description
          }));
        allEvents = [...allEvents, ...tasksWithDates];
      }
      
      // Get releases
      const releasesRes = await fetch(`${API_URL}/api/pms/releases`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      
      if (releasesRes.ok) {
        const releasesData = await releasesRes.json();
        const releasesWithDates = (releasesData.releases || [])
          .filter(r => r.release_date)
          .map(r => ({
            id: `release-${r.id}`,
            title: r.title,
            type: 'release',
            start_date: r.release_date,
            description: `Release: ${r.artist_name || 'Artiste'}`
          }));
        allEvents = [...allEvents, ...releasesWithDates];
      }
      
      setEvents(allEvents);
    } catch (err) {
      console.error('Failed to fetch events:', err);
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    fetchEvents();
  }, [fetchEvents]);

  // Calendar helpers
  const getDaysInMonth = (date) => {
    const year = date.getFullYear();
    const month = date.getMonth();
    const firstDay = new Date(year, month, 1);
    const lastDay = new Date(year, month + 1, 0);
    const days = [];
    
    // Add days from previous month
    const firstDayOfWeek = firstDay.getDay();
    const startOffset = firstDayOfWeek === 0 ? 6 : firstDayOfWeek - 1; // Monday start
    for (let i = startOffset; i > 0; i--) {
      days.push(new Date(year, month, 1 - i));
    }
    
    // Add days of current month
    for (let d = 1; d <= lastDay.getDate(); d++) {
      days.push(new Date(year, month, d));
    }
    
    // Add days from next month to complete grid
    const remaining = 42 - days.length;
    for (let i = 1; i <= remaining; i++) {
      days.push(new Date(year, month + 1, i));
    }
    
    return days;
  };

  const navigateMonth = (direction) => {
    setCurrentDate(prev => {
      const newDate = new Date(prev);
      newDate.setMonth(prev.getMonth() + direction);
      return newDate;
    });
  };

  // Event handlers
  const handleAddEvent = (date) => {
    setNewEventDate(date);
    setSelectedEvent(null);
    setShowModal(true);
  };

  const handleEventClick = (event) => {
    // Only edit planning events, not tasks/releases
    if (!event.id.startsWith('task-') && !event.id.startsWith('release-')) {
      setSelectedEvent(event);
      setShowModal(true);
    }
  };

  const handleSaveEvent = async (formData) => {
    try {
      const eventData = {
        ...formData,
        start_date: new Date(formData.start_date).toISOString(),
        end_date: formData.end_date ? new Date(formData.end_date).toISOString() : null
      };

      let url = `${API_URL}/api/pms/planning`;
      let method = 'POST';
      
      if (selectedEvent && !selectedEvent.id.startsWith('task-')) {
        url = `${API_URL}/api/pms/planning/${selectedEvent.id}`;
        method = 'PATCH';
      }

      const res = await fetch(url, {
        method,
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify(eventData)
      });

      if (res.ok) {
        fetchEvents();
        setShowModal(false);
        setSelectedEvent(null);
      }
    } catch (err) {
      console.error('Failed to save event:', err);
    }
  };

  const handleDeleteEvent = async (eventId) => {
    if (!window.confirm('Supprimer cet événement ?')) return;
    
    try {
      const res = await fetch(`${API_URL}/api/pms/planning/${eventId}`, {
        method: 'DELETE',
        headers: { 'Authorization': `Bearer ${token}` }
      });
      
      if (res.ok) {
        fetchEvents();
        setShowModal(false);
        setSelectedEvent(null);
      }
    } catch (err) {
      console.error('Failed to delete event:', err);
    }
  };

  // Filter events
  const filteredEvents = filter === 'all' 
    ? events 
    : events.filter(e => e.type === filter);

  const today = new Date();
  const days = getDaysInMonth(currentDate);
  const weekDays = ['Lun', 'Mar', 'Mer', 'Jeu', 'Ven', 'Sam', 'Dim'];

  return (
    <div className="planning-page" data-testid="planning-page">
      {/* Header */}
      <header className="planning-header">
        <div className="header-left">
          <Calendar size={28} />
          <div>
            <h1>Planning</h1>
            <p>Calendrier des releases, tâches et milestones</p>
          </div>
        </div>
        <div className="header-right">
          <button 
            className="btn-primary" 
            onClick={() => handleAddEvent(new Date())}
            data-testid="new-event-btn"
          >
            <Plus size={18} /> Nouvel événement
          </button>
        </div>
      </header>

      {/* Toolbar */}
      <div className="planning-toolbar">
        <div className="toolbar-left">
          <button onClick={() => navigateMonth(-1)} className="nav-btn">
            <ChevronLeft size={20} />
          </button>
          <h2>
            {currentDate.toLocaleDateString('fr-FR', { month: 'long', year: 'numeric' })}
          </h2>
          <button onClick={() => navigateMonth(1)} className="nav-btn">
            <ChevronRight size={20} />
          </button>
          <button 
            onClick={() => setCurrentDate(new Date())} 
            className="today-btn"
          >
            Aujourd'hui
          </button>
        </div>
        <div className="toolbar-right">
          <div className="filter-group">
            <Filter size={16} />
            <select value={filter} onChange={e => setFilter(e.target.value)}>
              <option value="all">Tous</option>
              <option value="release">Releases</option>
              <option value="task">Tâches</option>
              <option value="milestone">Milestones</option>
              <option value="marketing">Marketing</option>
            </select>
          </div>
          <div className="view-toggle">
            <button 
              className={view === 'month' ? 'active' : ''} 
              onClick={() => setView('month')}
            >
              <Grid size={16} />
            </button>
            <button 
              className={view === 'list' ? 'active' : ''} 
              onClick={() => setView('list')}
            >
              <List size={16} />
            </button>
          </div>
        </div>
      </div>

      {/* Calendar View */}
      {view === 'month' ? (
        <div className="calendar-grid">
          {/* Week headers */}
          <div className="week-header">
            {weekDays.map(day => (
              <div key={day} className="week-day">{day}</div>
            ))}
          </div>
          
          {/* Days grid */}
          <div className="days-grid">
            {days.map((date, i) => (
              <DayCell
                key={i}
                date={date}
                events={filteredEvents}
                isCurrentMonth={date.getMonth() === currentDate.getMonth()}
                isToday={date.toDateString() === today.toDateString()}
                onEventClick={handleEventClick}
                onAddClick={handleAddEvent}
              />
            ))}
          </div>
        </div>
      ) : (
        /* List View */
        <div className="events-list-view">
          {filteredEvents.length === 0 ? (
            <div className="empty-state">
              <Calendar size={48} />
              <p>Aucun événement</p>
            </div>
          ) : (
            filteredEvents
              .sort((a, b) => new Date(a.start_date || a.due_date) - new Date(b.start_date || b.due_date))
              .map(event => {
                const Icon = EVENT_ICONS[event.type] || Calendar;
                const eventDate = new Date(event.start_date || event.due_date);
                
                return (
                  <div 
                    key={event.id} 
                    className="event-list-item"
                    onClick={() => handleEventClick(event)}
                  >
                    <div 
                      className="event-type-indicator" 
                      style={{ backgroundColor: EVENT_COLORS[event.type] }}
                    />
                    <div className="event-date">
                      <span className="event-day">{eventDate.getDate()}</span>
                      <span className="event-month">
                        {eventDate.toLocaleDateString('fr-FR', { month: 'short' })}
                      </span>
                    </div>
                    <div className="event-details">
                      <div className="event-title-row">
                        <Icon size={16} />
                        <h4>{event.title}</h4>
                      </div>
                      {event.description && <p>{event.description}</p>}
                    </div>
                    <span className="event-type-badge">{event.type}</span>
                  </div>
                );
              })
          )}
        </div>
      )}

      {/* Event Modal */}
      {showModal && (
        <EventModal
          event={selectedEvent || { start_date: newEventDate?.toISOString() }}
          isNew={!selectedEvent}
          onClose={() => {
            setShowModal(false);
            setSelectedEvent(null);
          }}
          onSave={handleSaveEvent}
          onDelete={handleDeleteEvent}
        />
      )}

      {/* Legend */}
      <div className="calendar-legend">
        {Object.entries(EVENT_COLORS).filter(([k]) => k !== 'default').map(([type, color]) => (
          <div key={type} className="legend-item">
            <span className="legend-color" style={{ backgroundColor: color }} />
            <span>{type.charAt(0).toUpperCase() + type.slice(1)}</span>
          </div>
        ))}
      </div>
    </div>
  );
};

export default PlanningPage;
