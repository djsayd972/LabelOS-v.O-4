/**
 * Component: Dropdown
 * Menu dropdown
 */
import React, { useState } from 'react';
import { ChevronDown } from 'lucide-react';
import { cn } from '../utils/cn';
import { useClickOutside } from '../hooks/useClickOutside';
import './Dropdown.css';

export const Dropdown = ({
  trigger,
  children,
  align = 'left',
  className,
  ...props
}) => {
  const [isOpen, setIsOpen] = useState(false);
  const ref = useClickOutside(() => setIsOpen(false));
  
  return (
    <div ref={ref} className={cn('los-dropdown', className)} {...props}>
      <div onClick={() => setIsOpen(!isOpen)}>
        {trigger}
      </div>
      {isOpen && (
        <div className={cn('los-dropdown__menu', `los-dropdown__menu--${align}`)}>
          {children}
        </div>
      )}
    </div>
  );
};

export const DropdownItem = ({ 
  icon, 
  children, 
  danger = false,
  disabled = false,
  onClick, 
  className, 
  ...props 
}) => (
  <button
    className={cn(
      'los-dropdown__item',
      danger && 'los-dropdown__item--danger',
      disabled && 'los-dropdown__item--disabled',
      className
    )}
    onClick={onClick}
    disabled={disabled}
    {...props}
  >
    {icon && <span className="los-dropdown__item-icon">{icon}</span>}
    {children}
  </button>
);

export const DropdownDivider = () => <div className="los-dropdown__divider" />;
