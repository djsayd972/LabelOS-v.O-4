/**
 * Component: Container
 * Content wrapper with max-width
 */
import React from 'react';
import { cn } from '../utils/cn';
import './Container.css';

export const Container = ({
  children,
  size = 'default',
  padding = true,
  className,
  ...props
}) => {
  return (
    <div 
      className={cn(
        'los-container',
        `los-container--${size}`,
        padding && 'los-container--padded',
        className
      )} 
      {...props}
    >
      {children}
    </div>
  );
};
