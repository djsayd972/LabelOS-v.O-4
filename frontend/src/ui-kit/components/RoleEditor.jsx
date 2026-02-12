/**
 * Component: RoleEditor
 * RBAC role assignment interface
 */
import React from 'react';
import { Shield, ChevronDown } from 'lucide-react';
import { cn } from '../utils/cn';
import './RoleEditor.css';

const ROLE_CONFIG = {
  SUPER_ADMIN: { label: 'Super Admin', color: 'error', description: 'Accès total' },
  LABEL_ADMIN: { label: 'Admin Label', color: 'brand', description: 'Gestion du label' },
  A_AND_R: { label: 'A&R', color: 'info', description: 'Gestion artistique' },
  LEGAL: { label: 'Juridique', color: 'warning', description: 'Contrats et conformité' },
  FINANCE: { label: 'Finance', color: 'success', description: 'Gestion financière' },
  MARKETING: { label: 'Marketing', color: 'info', description: 'Promotion et communication' },
  ARTIST: { label: 'Artiste', color: 'brand', description: 'Accès artiste' },
  VIEWER: { label: 'Lecteur', color: 'neutral', description: 'Lecture seule' },
  PARTNER_VIEW: { label: 'Partenaire', color: 'neutral', description: 'Vue partenaire externe' }
};

export const RoleEditor = ({
  value,
  onChange,
  roles = Object.keys(ROLE_CONFIG),
  disabled = false,
  size = 'md',
  className,
  ...props
}) => {
  const currentRole = ROLE_CONFIG[value] || { label: value, color: 'neutral' };
  
  return (
    <div className={cn('los-role-editor', `los-role-editor--${size}`, className)} {...props}>
      <div className={cn('los-role-badge', `los-role-badge--${currentRole.color}`)}>
        <Shield size={14} />
        <span>{currentRole.label}</span>
      </div>
      
      {!disabled && (
        <select
          value={value}
          onChange={(e) => onChange?.(e.target.value)}
          className="los-role-editor__select"
          disabled={disabled}
        >
          {roles.map((role) => (
            <option key={role} value={role}>
              {ROLE_CONFIG[role]?.label || role} — {ROLE_CONFIG[role]?.description || ''}
            </option>
          ))}
        </select>
      )}
    </div>
  );
};

// Standalone role badge
export const RoleBadge = ({ role, size = 'md', className, ...props }) => {
  const config = ROLE_CONFIG[role] || { label: role, color: 'neutral' };
  
  return (
    <span 
      className={cn('los-role-badge', `los-role-badge--${config.color}`, `los-role-badge--${size}`, className)}
      {...props}
    >
      <Shield size={size === 'sm' ? 12 : 14} />
      <span>{config.label}</span>
    </span>
  );
};
