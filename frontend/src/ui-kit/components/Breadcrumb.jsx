/**
 * Component: Breadcrumb
 * Navigation path
 */
import React from 'react';
import { ChevronRight, Home } from 'lucide-react';
import { cn } from '../utils/cn';
import './Breadcrumb.css';

export const Breadcrumb = ({
  items = [],
  showHome = true,
  onNavigate,
  className,
  ...props
}) => {
  return (
    <nav className={cn('los-breadcrumb', className)} aria-label="Breadcrumb" {...props}>
      <ol className="los-breadcrumb__list">
        {showHome && (
          <li className="los-breadcrumb__item">
            <button 
              className="los-breadcrumb__link"
              onClick={() => onNavigate?.('/')}
              aria-label="Accueil"
            >
              <Home size={16} />
            </button>
            <ChevronRight size={14} className="los-breadcrumb__separator" />
          </li>
        )}
        {items.map((item, index) => (
          <li key={index} className="los-breadcrumb__item">
            {index === items.length - 1 ? (
              <span className="los-breadcrumb__current" aria-current="page">
                {item.label}
              </span>
            ) : (
              <>
                <button 
                  className="los-breadcrumb__link"
                  onClick={() => onNavigate?.(item.href)}
                >
                  {item.label}
                </button>
                <ChevronRight size={14} className="los-breadcrumb__separator" />
              </>
            )}
          </li>
        ))}
      </ol>
    </nav>
  );
};
