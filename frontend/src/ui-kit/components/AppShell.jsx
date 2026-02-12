/**
 * Component: AppShell
 * Main layout container with sidebar and topbar
 */
import React from 'react';
import { cn } from '../utils/cn';
import './AppShell.css';

export const AppShell = ({
  children,
  sidebar,
  topbar,
  sidebarCollapsed = false,
  className,
  ...props
}) => {
  return (
    <div 
      className={cn(
        'los-app-shell',
        sidebarCollapsed && 'los-app-shell--collapsed',
        className
      )} 
      {...props}
    >
      {topbar && (
        <header className="los-app-shell__topbar">
          {topbar}
        </header>
      )}
      <div className="los-app-shell__body">
        {sidebar && (
          <aside className="los-app-shell__sidebar">
            {sidebar}
          </aside>
        )}
        <main className="los-app-shell__main">
          {children}
        </main>
      </div>
    </div>
  );
};
