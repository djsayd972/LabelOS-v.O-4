/**
 * Component: ActivityFeed
 * Timeline of activities/events
 */
import React from 'react';
import { cn } from '../utils/cn';
import { formatRelativeTime } from '../utils/format';
import { Avatar } from './Avatar';
import './ActivityFeed.css';

export const ActivityFeed = ({
  items = [],
  emptyMessage = 'Aucune activité',
  className,
  ...props
}) => {
  if (items.length === 0) {
    return (
      <div className={cn('los-activity-feed los-activity-feed--empty', className)} {...props}>
        {emptyMessage}
      </div>
    );
  }
  
  return (
    <div className={cn('los-activity-feed', className)} {...props}>
      {items.map((item, index) => (
        <ActivityItem key={item.id || index} {...item} />
      ))}
    </div>
  );
};

export const ActivityItem = ({
  icon,
  user,
  action,
  target,
  timestamp,
  metadata,
  className,
  ...props
}) => {
  return (
    <div className={cn('los-activity-item', className)} {...props}>
      <div className="los-activity-item__indicator">
        {icon || (user && <Avatar name={user.name} src={user.avatar} size="sm" />)}
      </div>
      <div className="los-activity-item__content">
        <p className="los-activity-item__text">
          {user && <strong>{user.name}</strong>}
          {' '}{action}
          {target && <strong> {target}</strong>}
        </p>
        {metadata && (
          <div className="los-activity-item__metadata">
            {metadata}
          </div>
        )}
        <span className="los-activity-item__time">
          {formatRelativeTime(timestamp)}
        </span>
      </div>
    </div>
  );
};
