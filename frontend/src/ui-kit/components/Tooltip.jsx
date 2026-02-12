/**
 * Component: Tooltip
 * Contextual help text
 */
import React, { useState, useRef, useEffect } from 'react';
import { cn } from '../utils/cn';
import './Tooltip.css';

export const Tooltip = ({
  children,
  content,
  position = 'top',
  delay = 200,
  className,
  ...props
}) => {
  const [visible, setVisible] = useState(false);
  const timeoutRef = useRef(null);
  
  const showTooltip = () => {
    timeoutRef.current = setTimeout(() => setVisible(true), delay);
  };
  
  const hideTooltip = () => {
    if (timeoutRef.current) {
      clearTimeout(timeoutRef.current);
    }
    setVisible(false);
  };
  
  useEffect(() => {
    return () => {
      if (timeoutRef.current) {
        clearTimeout(timeoutRef.current);
      }
    };
  }, []);
  
  if (!content) return children;
  
  return (
    <div 
      className={cn('los-tooltip-wrapper', className)}
      onMouseEnter={showTooltip}
      onMouseLeave={hideTooltip}
      onFocus={showTooltip}
      onBlur={hideTooltip}
      {...props}
    >
      {children}
      {visible && (
        <div className={cn('los-tooltip', `los-tooltip--${position}`)} role="tooltip">
          {content}
        </div>
      )}
    </div>
  );
};
