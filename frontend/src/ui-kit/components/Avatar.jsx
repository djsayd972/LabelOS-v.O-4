/**
 * Component: Avatar
 * User/entity avatar
 */
import React from 'react';
import { User } from 'lucide-react';
import { cn } from '../utils/cn';
import './Avatar.css';

export const Avatar = ({
  src,
  alt,
  name,
  size = 'md',
  status,
  className,
  ...props
}) => {
  const initials = name
    ? name.split(' ').map(n => n[0]).join('').toUpperCase().slice(0, 2)
    : null;
  
  return (
    <div className={cn('los-avatar', `los-avatar--${size}`, className)} {...props}>
      {src ? (
        <img src={src} alt={alt || name} className="los-avatar__image" />
      ) : initials ? (
        <span className="los-avatar__initials">{initials}</span>
      ) : (
        <User className="los-avatar__fallback" />
      )}
      {status && (
        <span className={cn('los-avatar__status', `los-avatar__status--${status}`)} />
      )}
    </div>
  );
};

// Avatar Group
export const AvatarGroup = ({ children, max = 4, size = 'md', className, ...props }) => {
  const avatars = React.Children.toArray(children);
  const visible = avatars.slice(0, max);
  const remaining = avatars.length - max;
  
  return (
    <div className={cn('los-avatar-group', className)} {...props}>
      {visible.map((avatar, i) => (
        React.cloneElement(avatar, { 
          key: i, 
          size,
          className: cn(avatar.props.className, 'los-avatar-group__item')
        })
      ))}
      {remaining > 0 && (
        <div className={cn('los-avatar', `los-avatar--${size}`, 'los-avatar-group__more')}>
          <span className="los-avatar__initials">+{remaining}</span>
        </div>
      )}
    </div>
  );
};
