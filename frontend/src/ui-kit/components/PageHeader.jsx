/**
 * Component: PageHeader
 * Page title with breadcrumb and actions
 */
import React from 'react';
import { cn } from '../utils/cn';
import './PageHeader.css';

export const PageHeader = ({
  title,
  description,
  breadcrumb,
  actions,
  tabs,
  className,
  ...props
}) => {
  return (
    <div className={cn('los-page-header', className)} {...props}>
      {breadcrumb && (
        <div className="los-page-header__breadcrumb">
          {breadcrumb}
        </div>
      )}
      <div className="los-page-header__main">
        <div className="los-page-header__content">
          <h1 className="los-page-header__title">{title}</h1>
          {description && (
            <p className="los-page-header__description">{description}</p>
          )}
        </div>
        {actions && (
          <div className="los-page-header__actions">
            {actions}
          </div>
        )}
      </div>
      {tabs && (
        <div className="los-page-header__tabs">
          {tabs}
        </div>
      )}
    </div>
  );
};
