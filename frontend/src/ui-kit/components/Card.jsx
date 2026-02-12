/**
 * Component: Card
 * Container with elevation
 */
import React from 'react';
import { cn } from '../utils/cn';
import './Card.css';

export const Card = React.forwardRef(({
  children,
  padding = 'md',
  variant = 'default',
  interactive = false,
  selected = false,
  className,
  ...props
}, ref) => {
  const classes = cn(
    'los-card',
    `los-card--${variant}`,
    `los-card--padding-${padding}`,
    interactive && 'los-card--interactive',
    selected && 'los-card--selected',
    className
  );
  
  return (
    <div ref={ref} className={classes} {...props}>
      {children}
    </div>
  );
});

Card.displayName = 'Card';

// Sub-components
export const CardHeader = ({ children, className, ...props }) => (
  <div className={cn('los-card__header', className)} {...props}>
    {children}
  </div>
);

export const CardTitle = ({ children, className, ...props }) => (
  <h3 className={cn('los-card__title', className)} {...props}>
    {children}
  </h3>
);

export const CardDescription = ({ children, className, ...props }) => (
  <p className={cn('los-card__description', className)} {...props}>
    {children}
  </p>
);

export const CardContent = ({ children, className, ...props }) => (
  <div className={cn('los-card__content', className)} {...props}>
    {children}
  </div>
);

export const CardFooter = ({ children, className, ...props }) => (
  <div className={cn('los-card__footer', className)} {...props}>
    {children}
  </div>
);
