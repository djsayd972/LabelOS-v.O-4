/**
 * Component: StatusPill
 * Status indicator badge
 */
import React from 'react';
import { cn } from '../utils/cn';
import './StatusPill.css';

const STATUS_CONFIG = {
  // Workflow states
  draft: { color: 'neutral', label: 'Brouillon' },
  pending: { color: 'warning', label: 'En attente' },
  in_progress: { color: 'info', label: 'En cours' },
  review: { color: 'warning', label: 'À valider' },
  approved: { color: 'success', label: 'Approuvé' },
  rejected: { color: 'error', label: 'Refusé' },
  completed: { color: 'success', label: 'Terminé' },
  cancelled: { color: 'neutral', label: 'Annulé' },
  
  // Release states
  released: { color: 'success', label: 'Sorti' },
  scheduled: { color: 'info', label: 'Planifié' },
  
  // Contract states
  active: { color: 'success', label: 'Actif' },
  expired: { color: 'neutral', label: 'Expiré' },
  terminated: { color: 'error', label: 'Résilié' },
  
  // Payment states
  paid: { color: 'success', label: 'Payé' },
  unpaid: { color: 'warning', label: 'Non payé' },
  overdue: { color: 'error', label: 'En retard' },
  
  // Generic
  enabled: { color: 'success', label: 'Activé' },
  disabled: { color: 'neutral', label: 'Désactivé' },
  
  // LCX Export
  processing: { color: 'info', label: 'En cours' },
  failed: { color: 'error', label: 'Échec' },
};

export const StatusPill = ({
  status,
  color,
  label,
  size = 'md',
  icon,
  dot = false,
  className,
  ...props
}) => {
  const config = STATUS_CONFIG[status?.toLowerCase()] || {};
  const resolvedColor = color || config.color || 'neutral';
  const resolvedLabel = label || config.label || status;
  
  const classes = cn(
    'los-status-pill',
    `los-status-pill--${resolvedColor}`,
    `los-status-pill--${size}`,
    dot && 'los-status-pill--dot',
    className
  );
  
  return (
    <span className={classes} {...props}>
      {dot && <span className="los-status-pill__dot" />}
      {icon && <span className="los-status-pill__icon">{icon}</span>}
      <span className="los-status-pill__label">{resolvedLabel}</span>
    </span>
  );
};
