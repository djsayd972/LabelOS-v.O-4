/**
 * Component: Button
 * Primary interactive element
 * 
 * Variants: primary, secondary, ghost, danger
 * Sizes: sm, md, lg
 */
import React from 'react';
import { cn } from '../utils/cn';
import './Button.css';

export const Button = React.forwardRef(({
  children,
  variant = 'primary',
  size = 'md',
  disabled = false,
  loading = false,
  icon,
  iconPosition = 'left',
  fullWidth = false,
  type = 'button',
  className,
  ...props
}, ref) => {
  const classes = cn(
    'los-btn',
    `los-btn--${variant}`,
    `los-btn--${size}`,
    fullWidth && 'los-btn--full',
    loading && 'los-btn--loading',
    disabled && 'los-btn--disabled',
    className
  );
  
  return (
    <button
      ref={ref}
      type={type}
      className={classes}
      disabled={disabled || loading}
      {...props}
    >
      {loading && (
        <span className="los-btn__spinner" aria-hidden="true">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <circle cx="12" cy="12" r="10" opacity="0.25" />
            <path d="M12 2a10 10 0 0 1 10 10" strokeLinecap="round" />
          </svg>
        </span>
      )}
      {icon && iconPosition === 'left' && !loading && (
        <span className="los-btn__icon los-btn__icon--left">{icon}</span>
      )}
      <span className="los-btn__label">{children}</span>
      {icon && iconPosition === 'right' && !loading && (
        <span className="los-btn__icon los-btn__icon--right">{icon}</span>
      )}
    </button>
  );
});

Button.displayName = 'Button';
