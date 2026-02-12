/**
 * Component: TopBar
 * Application header bar
 */
import React from 'react';
import { cn } from '../utils/cn';
import './TopBar.css';

export const TopBar = ({
  logo,
  navigation,
  actions,
  className,
  ...props
}) => {
  return (
    <div className={cn('los-topbar', className)} {...props}>
      <div className="los-topbar__left">
        {logo && <div className="los-topbar__logo">{logo}</div>}
        {navigation && <nav className="los-topbar__nav">{navigation}</nav>}
      </div>
      {actions && (
        <div className="los-topbar__actions">
          {actions}
        </div>
      )}
    </div>
  );
};
