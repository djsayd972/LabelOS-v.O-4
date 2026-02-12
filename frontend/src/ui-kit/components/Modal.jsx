/**
 * Component: Modal
 * Dialog overlay
 */
import React, { useEffect, useCallback } from 'react';
import { X } from 'lucide-react';
import { cn } from '../utils/cn';
import { useKeyPress } from '../hooks/useKeyPress';
import './Modal.css';

export const Modal = ({
  isOpen,
  onClose,
  title,
  description,
  children,
  size = 'md',
  showClose = true,
  closeOnOverlay = true,
  closeOnEscape = true,
  className,
  ...props
}) => {
  // Close on Escape
  useKeyPress('Escape', onClose, { enabled: isOpen && closeOnEscape });
  
  // Lock body scroll
  useEffect(() => {
    if (isOpen) {
      document.body.style.overflow = 'hidden';
    } else {
      document.body.style.overflow = '';
    }
    return () => {
      document.body.style.overflow = '';
    };
  }, [isOpen]);
  
  const handleOverlayClick = useCallback((e) => {
    if (closeOnOverlay && e.target === e.currentTarget) {
      onClose();
    }
  }, [closeOnOverlay, onClose]);
  
  if (!isOpen) return null;
  
  return (
    <div 
      className="los-modal-overlay"
      onClick={handleOverlayClick}
      role="dialog"
      aria-modal="true"
      aria-labelledby={title ? 'modal-title' : undefined}
    >
      <div 
        className={cn('los-modal', `los-modal--${size}`, className)}
        {...props}
      >
        {(title || showClose) && (
          <div className="los-modal__header">
            <div className="los-modal__header-text">
              {title && (
                <h2 id="modal-title" className="los-modal__title">{title}</h2>
              )}
              {description && (
                <p className="los-modal__description">{description}</p>
              )}
            </div>
            {showClose && (
              <button 
                className="los-modal__close"
                onClick={onClose}
                aria-label="Fermer"
              >
                <X size={20} />
              </button>
            )}
          </div>
        )}
        <div className="los-modal__content">
          {children}
        </div>
      </div>
    </div>
  );
};

// Modal Footer helper
export const ModalFooter = ({ children, className, ...props }) => (
  <div className={cn('los-modal__footer', className)} {...props}>
    {children}
  </div>
);
