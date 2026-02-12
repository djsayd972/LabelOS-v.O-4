/**
 * Component: ExportJobCard
 * LCX Export job display
 */
import React from 'react';
import { FileArchive, Download, Shield, Clock, CheckCircle, XCircle, RefreshCw } from 'lucide-react';
import { cn } from '../utils/cn';
import { formatRelativeTime, formatBytes } from '../utils/format';
import { StatusPill } from './StatusPill';
import { Button } from './Button';
import './ExportJobCard.css';

const STATUS_ICONS = {
  pending: Clock,
  processing: RefreshCw,
  completed: CheckCircle,
  failed: XCircle
};

export const ExportJobCard = ({
  exportId,
  type,
  mode,
  status,
  createdAt,
  fileCount,
  totalSize,
  merkleRoot,
  error,
  onDownload,
  onVerify,
  className,
  ...props
}) => {
  const StatusIcon = STATUS_ICONS[status] || Clock;
  
  return (
    <div className={cn('los-export-card', className)} {...props}>
      <div className="los-export-card__icon">
        <FileArchive size={24} />
      </div>
      
      <div className="los-export-card__content">
        <div className="los-export-card__header">
          <span className="los-export-card__type">{type}</span>
          <StatusPill status={status} size="sm" />
        </div>
        
        <div className="los-export-card__meta">
          <span>Mode: {mode}</span>
          <span>•</span>
          <span>{formatRelativeTime(createdAt)}</span>
          {fileCount > 0 && (
            <>
              <span>•</span>
              <span>{fileCount} fichiers ({formatBytes(totalSize)})</span>
            </>
          )}
        </div>
        
        {merkleRoot && (
          <div className="los-export-card__merkle">
            <Shield size={12} />
            <code>{merkleRoot.substring(0, 24)}...</code>
          </div>
        )}
        
        {error && (
          <div className="los-export-card__error">
            <XCircle size={12} />
            <span>{error}</span>
          </div>
        )}
      </div>
      
      {status === 'completed' && (
        <div className="los-export-card__actions">
          <Button
            variant="ghost"
            size="sm"
            icon={<Download size={16} />}
            onClick={() => onDownload?.(exportId)}
            aria-label="Télécharger"
          />
          <Button
            variant="ghost"
            size="sm"
            icon={<Shield size={16} />}
            onClick={() => onVerify?.(exportId)}
            aria-label="Vérifier"
          />
        </div>
      )}
    </div>
  );
};
