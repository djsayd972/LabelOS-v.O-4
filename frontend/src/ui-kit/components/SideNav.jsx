/**
 * Component: SideNav
 * Sidebar navigation
 */
import React from 'react';
import { cn } from '../utils/cn';
import './SideNav.css';

export const SideNav = ({
  header,
  children,
  footer,
  collapsed = false,
  className,
  ...props
}) => {
  return (
    <nav className={cn('los-sidenav', collapsed && 'los-sidenav--collapsed', className)} {...props}>
      {header && <div className="los-sidenav__header">{header}</div>}
      <div className="los-sidenav__content">{children}</div>
      {footer && <div className="los-sidenav__footer">{footer}</div>}
    </nav>
  );
};

export const SideNavGroup = ({ label, children, className, ...props }) => (
  <div className={cn('los-sidenav-group', className)} {...props}>
    {label && <div className="los-sidenav-group__label">{label}</div>}
    <div className="los-sidenav-group__items">{children}</div>
  </div>
);

export const SideNavItem = ({ 
  icon, 
  label, 
  active = false, 
  badge,
  onClick,
  className, 
  ...props 
}) => (
  <button 
    className={cn('los-sidenav-item', active && 'los-sidenav-item--active', className)}
    onClick={onClick}
    {...props}
  >
    {icon && <span className="los-sidenav-item__icon">{icon}</span>}
    <span className="los-sidenav-item__label">{label}</span>
    {badge && <span className="los-sidenav-item__badge">{badge}</span>}
  </button>
);
