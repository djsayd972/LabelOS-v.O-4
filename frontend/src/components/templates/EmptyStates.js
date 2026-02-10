// LabelOS V3 - Empty State Component
// Professional empty states with actions
// NON-DESTRUCTIVE: New reusable component

import { useNavigate } from 'react-router-dom';
import { 
  Music, FolderKanban, Users, FileText, ListTodo,
  Plus, Sparkles, ArrowRight, Download
} from 'lucide-react';
import './EmptyStates.css';

// Icon mapping
const ICONS = {
  releases: Music,
  projects: FolderKanban,
  artists: Users,
  documents: FileText,
  tasks: ListTodo,
  default: FolderKanban
};

// Empty state templates per entity type
const EMPTY_STATE_CONFIG = {
  releases: {
    title: "Aucune release",
    description: "Commencez à créer votre catalogue musical",
    primaryAction: { label: "Nouvelle Release", path: "/pms/releases/new" },
    secondaryAction: { label: "Importer", path: "/import/releases" },
    demoAction: true,
    tips: [
      "Utilisez les templates pour gagner du temps",
      "Importez depuis un fichier CSV",
      "Générez des données démo pour explorer"
    ]
  },
  artists: {
    title: "Aucun artiste",
    description: "Ajoutez vos premiers artistes au roster",
    primaryAction: { label: "Ajouter Artiste", path: "/artists/new" },
    secondaryAction: { label: "Importer CSV", path: "/import/artists" },
    demoAction: true,
    tips: [
      "Complétez les profils pour le suivi",
      "Liez les artistes aux releases",
      "Gérez les contrats dans Legal Vault"
    ]
  },
  tasks: {
    title: "Aucune tâche",
    description: "Organisez votre workflow avec des tâches",
    primaryAction: { label: "Créer Tâche", path: "/pms/tasks/new" },
    secondaryAction: { label: "Voir Templates", onClick: "templates" },
    demoAction: true,
    tips: [
      "Utilisez les priorités (haute/moyenne/basse)",
      "Assignez à des membres de l'équipe",
      "Suivez les deadlines"
    ]
  },
  projects: {
    title: "Aucun projet",
    description: "Créez des projets pour organiser vos releases",
    primaryAction: { label: "Nouveau Projet", path: "/projects/new" },
    secondaryAction: null,
    demoAction: true,
    tips: [
      "Regroupez les releases par projet",
      "Suivez la progression",
      "Collaborez en équipe"
    ]
  },
  documents: {
    title: "Aucun document",
    description: "Stockez vos contrats et documents légaux",
    primaryAction: { label: "Uploader Document", path: "/legal-vault/upload" },
    secondaryAction: null,
    demoAction: false,
    tips: [
      "Documents chiffrés et sécurisés",
      "Contrôle d'accès par rôle",
      "Historique des versions"
    ]
  },
  team: {
    title: "Équipe vide",
    description: "Invitez des membres pour collaborer",
    primaryAction: { label: "Inviter Membre", path: "/admin/members" },
    secondaryAction: null,
    demoAction: false,
    tips: [
      "Définissez les rôles avec précision",
      "Utilisez les permissions RBAC",
      "Gérez les accès depuis le panel admin"
    ]
  }
};

export const EmptyState = ({ 
  type = 'default', 
  customTitle,
  customDescription,
  onGenerateDemo,
  showTips = true,
  compact = false
}) => {
  const navigate = useNavigate();
  const config = EMPTY_STATE_CONFIG[type] || EMPTY_STATE_CONFIG.releases;
  const Icon = ICONS[type] || ICONS.default;

  const title = customTitle || config.title;
  const description = customDescription || config.description;

  const handlePrimaryAction = () => {
    if (config.primaryAction?.path) {
      navigate(config.primaryAction.path);
    }
  };

  const handleSecondaryAction = () => {
    if (config.secondaryAction?.path) {
      navigate(config.secondaryAction.path);
    } else if (config.secondaryAction?.onClick === 'templates') {
      // Could open a templates modal
      console.log('Open templates');
    }
  };

  if (compact) {
    return (
      <div className="empty-state compact" data-testid={`empty-${type}`}>
        <Icon size={24} />
        <p>{title}</p>
        <button onClick={handlePrimaryAction} className="btn-sm">
          <Plus size={14} /> Créer
        </button>
      </div>
    );
  }

  return (
    <div className="empty-state" data-testid={`empty-${type}`}>
      <div className="empty-icon">
        <Icon size={48} />
      </div>
      
      <h3>{title}</h3>
      <p className="empty-description">{description}</p>

      <div className="empty-actions">
        <button onClick={handlePrimaryAction} className="btn-primary">
          <Plus size={18} /> {config.primaryAction?.label || 'Créer'}
        </button>
        
        {config.secondaryAction && (
          <button onClick={handleSecondaryAction} className="btn-secondary">
            <Download size={18} /> {config.secondaryAction.label}
          </button>
        )}

        {config.demoAction && onGenerateDemo && (
          <button onClick={onGenerateDemo} className="btn-demo">
            <Sparkles size={18} /> Générer données démo
          </button>
        )}
      </div>

      {showTips && config.tips && (
        <div className="empty-tips">
          <h4>Conseils</h4>
          <ul>
            {config.tips.map((tip, idx) => (
              <li key={idx}>
                <ArrowRight size={12} /> {tip}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
};

// Quick empty state for inline use
export const InlineEmpty = ({ message, actionLabel, onAction }) => (
  <div className="inline-empty">
    <span>{message}</span>
    {actionLabel && onAction && (
      <button onClick={onAction}>{actionLabel}</button>
    )}
  </div>
);

export default EmptyState;
