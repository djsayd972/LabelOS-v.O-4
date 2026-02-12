/**
 * Component: EmptyState
 * Placeholder for empty data
 */
import React from 'react';
import { cn } from '../utils/cn';
import './EmptyState.css';

export const EmptyState = ({
  icon,
  title,
  description,
  action,
  size = 'md',
  className,
  ...props
}) => {
  return (
    <div className={cn('los-empty-state', `los-empty-state--${size}`, className)} {...props}>
      {icon && (
        <div className="los-empty-state__icon">
          {icon}
        </div>
      )}
      {title && (
        <h3 className="los-empty-state__title">{title}</h3>
      )}
      {description && (
        <p className="los-empty-state__description">{description}</p>
      )}
      {action && (
        <div className="los-empty-state__action">
          {action}
        </div>
      )}
    </div>
  );
};
