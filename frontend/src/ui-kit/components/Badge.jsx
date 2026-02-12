/**
 * Component: Badge
 * Small label/count indicator
 */
import React from 'react';
import { cn } from '../utils/cn';
import './Badge.css';

export const Badge = ({
  children,
  variant = 'default',
  size = 'md',
  className,
  ...props
}) => {
  return (
    <span 
      className={cn('los-badge', `los-badge--${variant}`, `los-badge--${size}`, className)} 
      {...props}
    >
      {children}
    </span>
  );
};
