/**
 * Component: Progress
 * Progress bar indicator
 */
import React from 'react';
import { cn } from '../utils/cn';
import './Progress.css';

export const Progress = ({
  value = 0,
  max = 100,
  size = 'md',
  color = 'brand',
  showLabel = false,
  label,
  className,
  ...props
}) => {
  const percentage = Math.min(100, Math.max(0, (value / max) * 100));
  
  return (
    <div className={cn('los-progress', `los-progress--${size}`, className)} {...props}>
      {showLabel && (
        <div className="los-progress__header">
          <span className="los-progress__label">{label}</span>
          <span className="los-progress__value">{Math.round(percentage)}%</span>
        </div>
      )}
      <div className="los-progress__track" role="progressbar" aria-valuenow={value} aria-valuemax={max}>
        <div 
          className={cn('los-progress__fill', `los-progress__fill--${color}`)}
          style={{ width: `${percentage}%` }}
        />
      </div>
    </div>
  );
};
