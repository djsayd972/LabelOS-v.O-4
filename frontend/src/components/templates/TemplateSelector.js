// LabelOS V3 - Template Selector
// Quick start templates for releases, tasks, projects
// NON-DESTRUCTIVE: New component

import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../Auth';
import { 
  Music, Disc, Album, ListMusic, CheckSquare,
  ArrowRight, X, Sparkles, FileText
} from 'lucide-react';
import './TemplateSelector.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

// Release templates
const RELEASE_TEMPLATES = [
  {
    id: 'single',
    name: 'Single Standard',
    icon: Music,
    description: '1 titre avec artwork et métadonnées',
    type: 'SINGLE',
    tracks: 1,
    tasks: 6
  },
  {
    id: 'ep',
    name: 'EP (3-6 titres)',
    icon: Disc,
    description: 'Mini-album avec planning production',
    type: 'EP',
    tracks: 5,
    tasks: 7
  },
  {
    id: 'album',
    name: 'Album Complet',
    icon: Album,
    description: 'Workflow complet pour album',
    type: 'ALBUM',
    tracks: 12,
    tasks: 13
  },
  {
    id: 'compilation',
    name: 'Compilation',
    icon: ListMusic,
    description: 'Collection multi-artistes',
    type: 'COMPILATION',
    tracks: 15,
    tasks: 8
  }
];

// Task templates
const TASK_TEMPLATES = [
  {
    id: 'release_prep',
    name: 'Préparation Sortie',
    description: '5 tâches essentielles avant release',
    tasks: 5,
    categories: ['Production', 'Creative', 'Distribution', 'Marketing']
  },
  {
    id: 'artist_onboarding',
    name: 'Onboarding Artiste',
    description: 'Checklist intégration nouvel artiste',
    tasks: 5,
    categories: ['Legal', 'Finance', 'Admin']
  },
  {
    id: 'marketing_campaign',
    name: 'Campagne Marketing',
    description: 'Plan promotion complet',
    tasks: 7,
    categories: ['Marketing', 'Creative', 'Finance']
  }
];

// Template card
const TemplateCard = ({ template, type, onSelect, selected }) => {
  const Icon = template.icon || CheckSquare;
  
  return (
    <button 
      className={`template-card ${selected ? 'selected' : ''}`}
      onClick={() => onSelect(template)}
      data-testid={`template-${template.id}`}
    >
      <div className="template-icon">
        <Icon size={24} />
      </div>
      <div className="template-content">
        <h4>{template.name}</h4>
        <p>{template.description}</p>
        <div className="template-meta">
          {type === 'release' && (
            <>
              <span>{template.tracks} titre(s)</span>
              <span>{template.tasks} tâches</span>
            </>
          )}
          {type === 'task' && (
            <>
              <span>{template.tasks} tâches</span>
              <span>{template.categories?.length} catégories</span>
            </>
          )}
        </div>
      </div>
      {selected && <div className="selected-indicator">✓</div>}
    </button>
  );
};

export const TemplateSelector = ({ 
  type = 'release', 
  onSelect, 
  onClose,
  showModal = true 
}) => {
  const navigate = useNavigate();
  const { token } = useAuth();
  const [selected, setSelected] = useState(null);
  const [loading, setLoading] = useState(false);

  const templates = type === 'release' ? RELEASE_TEMPLATES : TASK_TEMPLATES;

  const handleSelect = (template) => {
    setSelected(template);
    if (onSelect) {
      onSelect(template);
    }
  };

  const handleCreate = async () => {
    if (!selected) return;
    
    setLoading(true);
    
    try {
      if (type === 'release') {
        // Navigate to create form with template pre-filled
        navigate(`/pms/releases/new?template=${selected.id}`);
      } else if (type === 'task') {
        // Create tasks from template
        const res = await fetch(`${API_URL}/api/pms/tasks/from-template`, {
          method: 'POST',
          headers: {
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json'
          },
          body: JSON.stringify({ template_id: selected.id })
        });
        
        if (res.ok) {
          navigate('/pms/tasks');
        }
      }
    } catch (err) {
      console.error('Failed to create from template:', err);
    } finally {
      setLoading(false);
      if (onClose) onClose();
    }
  };

  const content = (
    <div className="template-selector" data-testid="template-selector">
      <div className="selector-header">
        <div>
          <h2>Choisir un template</h2>
          <p>Démarrez rapidement avec un modèle pré-configuré</p>
        </div>
        {onClose && (
          <button className="close-btn" onClick={onClose}>
            <X size={20} />
          </button>
        )}
      </div>

      <div className="templates-grid">
        {templates.map(template => (
          <TemplateCard
            key={template.id}
            template={template}
            type={type}
            onSelect={handleSelect}
            selected={selected?.id === template.id}
          />
        ))}
      </div>

      <div className="selector-footer">
        <button 
          className="btn-secondary" 
          onClick={() => type === 'release' ? navigate('/pms/releases/new') : navigate('/pms/tasks/new')}
        >
          <FileText size={18} /> Créer vide
        </button>
        <button 
          className="btn-primary" 
          onClick={handleCreate}
          disabled={!selected || loading}
        >
          {loading ? 'Création...' : (
            <>
              <Sparkles size={18} /> Utiliser ce template
            </>
          )}
        </button>
      </div>
    </div>
  );

  if (!showModal) {
    return content;
  }

  return (
    <div className="template-modal-overlay" onClick={onClose}>
      <div className="template-modal" onClick={e => e.stopPropagation()}>
        {content}
      </div>
    </div>
  );
};

// Simple template button to trigger selector
export const TemplateButton = ({ type, onOpenSelector }) => (
  <button className="template-trigger-btn" onClick={onOpenSelector}>
    <Sparkles size={16} /> Utiliser un template
  </button>
);

export default TemplateSelector;
