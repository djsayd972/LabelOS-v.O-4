/**
 * Component: ConfirmDialog
 * Confirmation modal for destructive actions
 */
import React from 'react';
import { AlertTriangle } from 'lucide-react';
import { Modal, ModalFooter } from './Modal';
import { Button } from './Button';
import { cn } from '../utils/cn';
import './ConfirmDialog.css';

export const ConfirmDialog = ({
  isOpen,
  onClose,
  onConfirm,
  title = 'Confirmer l\'action',
  message,
  confirmLabel = 'Confirmer',
  cancelLabel = 'Annuler',
  variant = 'danger',
  loading = false,
  className,
  ...props
}) => {
  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      size="sm"
      showClose={false}
      className={cn('los-confirm-dialog', className)}
      {...props}
    >
      <div className={cn('los-confirm-dialog__body', `los-confirm-dialog--${variant}`)}>
        <div className="los-confirm-dialog__icon">
          <AlertTriangle size={24} />
        </div>
        <h3 className="los-confirm-dialog__title">{title}</h3>
        {message && (
          <p className="los-confirm-dialog__message">{message}</p>
        )}
      </div>
      <ModalFooter>
        <Button variant="secondary" onClick={onClose} disabled={loading}>
          {cancelLabel}
        </Button>
        <Button 
          variant={variant === 'danger' ? 'danger' : 'primary'} 
          onClick={onConfirm}
          loading={loading}
        >
          {confirmLabel}
        </Button>
      </ModalFooter>
    </Modal>
  );
};
