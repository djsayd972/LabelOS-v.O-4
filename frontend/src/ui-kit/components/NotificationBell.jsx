/**
 * Component: NotificationBell
 * Notification indicator with dropdown
 */
import React from 'react';
import { Bell } from 'lucide-react';
import { cn } from '../utils/cn';
import './NotificationBell.css';

export const NotificationBell = ({
  count = 0,
  onClick,
  className,
  ...props
}) => {
  const hasNotifications = count > 0;
  
  return (
    <button
      className={cn('los-notification-bell', className)}
      onClick={onClick}
      aria-label={`Notifications${hasNotifications ? ` (${count})` : ''}`}
      {...props}
    >
      <Bell size={20} />
      {hasNotifications && (
        <span className="los-notification-bell__badge">
          {count > 99 ? '99+' : count}
        </span>
      )}
    </button>
  );
};
