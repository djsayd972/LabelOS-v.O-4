/**
 * Component: Toast
 * Notification toasts
 */
import React, { createContext, useContext, useState, useCallback } from 'react';
import { CheckCircle, AlertCircle, AlertTriangle, Info, X } from 'lucide-react';
import { cn } from '../utils/cn';
import './Toast.css';

// Context
const ToastContext = createContext(null);

// Provider
export const ToastProvider = ({ children }) => {
  const [toasts, setToasts] = useState([]);
  
  const addToast = useCallback((toast) => {
    const id = Date.now() + Math.random();
    const newToast = {
      id,
      duration: 5000,
      ...toast
    };
    
    setToasts(prev => [...prev, newToast]);
    
    if (newToast.duration > 0) {
      setTimeout(() => {
        setToasts(prev => prev.filter(t => t.id !== id));
      }, newToast.duration);
    }
    
    return id;
  }, []);
  
  const removeToast = useCallback((id) => {
    setToasts(prev => prev.filter(t => t.id !== id));
  }, []);
  
  const toast = {
    show: addToast,
    success: (message, options = {}) => addToast({ type: 'success', message, ...options }),
    error: (message, options = {}) => addToast({ type: 'error', message, ...options }),
    warning: (message, options = {}) => addToast({ type: 'warning', message, ...options }),
    info: (message, options = {}) => addToast({ type: 'info', message, ...options }),
    dismiss: removeToast,
    dismissAll: () => setToasts([])
  };
  
  return (
    <ToastContext.Provider value={toast}>
      {children}
      <ToastContainer toasts={toasts} onRemove={removeToast} />
    </ToastContext.Provider>
  );
};

// Hook
export const useToast = () => {
  const context = useContext(ToastContext);
  if (!context) {
    throw new Error('useToast must be used within ToastProvider');
  }
  return context;
};

// Toast Container
const ToastContainer = ({ toasts, onRemove }) => {
  if (toasts.length === 0) return null;
  
  return (
    <div className="los-toast-container">
      {toasts.map(toast => (
        <Toast key={toast.id} {...toast} onClose={() => onRemove(toast.id)} />
      ))}
    </div>
  );
};

// Toast Component
export const Toast = ({
  type = 'info',
  title,
  message,
  action,
  onClose,
  className,
  ...props
}) => {
  const icons = {
    success: CheckCircle,
    error: AlertCircle,
    warning: AlertTriangle,
    info: Info
  };
  
  const Icon = icons[type] || Info;
  
  return (
    <div className={cn('los-toast', `los-toast--${type}`, className)} role="alert" {...props}>
      <span className="los-toast__icon">
        <Icon size={20} />
      </span>
      <div className="los-toast__content">
        {title && <p className="los-toast__title">{title}</p>}
        <p className="los-toast__message">{message}</p>
        {action && (
          <button className="los-toast__action" onClick={action.onClick}>
            {action.label}
          </button>
        )}
      </div>
      <button className="los-toast__close" onClick={onClose} aria-label="Fermer">
        <X size={16} />
      </button>
    </div>
  );
};
