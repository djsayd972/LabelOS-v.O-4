/**
 * Component: UploadDropzone
 * File upload area
 */
import React, { useCallback, useState } from 'react';
import { Upload, File, X } from 'lucide-react';
import { cn } from '../utils/cn';
import { formatBytes } from '../utils/format';
import './UploadDropzone.css';

export const UploadDropzone = ({
  onUpload,
  accept,
  maxSize,
  multiple = false,
  disabled = false,
  label = 'Glisser des fichiers ou cliquer pour parcourir',
  hint,
  className,
  ...props
}) => {
  const [isDragging, setIsDragging] = useState(false);
  const [files, setFiles] = useState([]);
  
  const handleDragOver = useCallback((e) => {
    e.preventDefault();
    if (!disabled) setIsDragging(true);
  }, [disabled]);
  
  const handleDragLeave = useCallback(() => {
    setIsDragging(false);
  }, []);
  
  const handleDrop = useCallback((e) => {
    e.preventDefault();
    setIsDragging(false);
    if (disabled) return;
    
    const droppedFiles = Array.from(e.dataTransfer.files);
    handleFiles(droppedFiles);
  }, [disabled]);
  
  const handleInputChange = useCallback((e) => {
    const selectedFiles = Array.from(e.target.files);
    handleFiles(selectedFiles);
  }, []);
  
  const handleFiles = (newFiles) => {
    const validFiles = newFiles.filter(file => {
      if (maxSize && file.size > maxSize) return false;
      if (accept) {
        const acceptedTypes = accept.split(',').map(t => t.trim());
        return acceptedTypes.some(type => {
          if (type.startsWith('.')) {
            return file.name.endsWith(type);
          }
          return file.type.match(type.replace('*', '.*'));
        });
      }
      return true;
    });
    
    const updated = multiple ? [...files, ...validFiles] : validFiles.slice(0, 1);
    setFiles(updated);
    onUpload?.(updated);
  };
  
  const removeFile = (index) => {
    const updated = files.filter((_, i) => i !== index);
    setFiles(updated);
    onUpload?.(updated);
  };
  
  return (
    <div className={cn('los-upload', disabled && 'los-upload--disabled', className)} {...props}>
      <div
        className={cn('los-upload__dropzone', isDragging && 'los-upload__dropzone--active')}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
      >
        <input
          type="file"
          accept={accept}
          multiple={multiple}
          disabled={disabled}
          onChange={handleInputChange}
          className="los-upload__input"
        />
        <Upload size={32} className="los-upload__icon" />
        <p className="los-upload__label">{label}</p>
        {hint && <p className="los-upload__hint">{hint}</p>}
      </div>
      
      {files.length > 0 && (
        <ul className="los-upload__files">
          {files.map((file, index) => (
            <li key={index} className="los-upload__file">
              <File size={16} />
              <span className="los-upload__filename">{file.name}</span>
              <span className="los-upload__filesize">{formatBytes(file.size)}</span>
              <button 
                className="los-upload__remove"
                onClick={() => removeFile(index)}
                aria-label="Supprimer"
              >
                <X size={14} />
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
};
