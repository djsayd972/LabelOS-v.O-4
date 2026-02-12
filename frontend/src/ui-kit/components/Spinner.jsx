/**
 * Component: Spinner
 * Loading indicator
 */
import React from 'react';
import { cn } from '../utils/cn';
import './Spinner.css';

export const Spinner = ({
  size = 'md',
  color = 'brand',
  className,
  ...props
}) => {
  return (
    <div 
      className={cn('los-spinner', `los-spinner--${size}`, `los-spinner--${color}`, className)} 
      role="status"
      aria-label="Chargement..."
      {...props}
    >
      <svg viewBox="0 0 24 24" fill="none">
        <circle cx="12" cy="12" r="10" strokeWidth="2" className="los-spinner__track" />
        <path d="M12 2a10 10 0 0 1 10 10" strokeWidth="2" strokeLinecap="round" className="los-spinner__arc" />
      </svg>
    </div>
  );
};
