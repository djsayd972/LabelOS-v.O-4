/**
 * Component: Select
 * Dropdown selection
 */
import React, { useState, useId } from 'react';
import { ChevronDown } from 'lucide-react';
import { cn } from '../utils/cn';
import './Select.css';

export const Select = React.forwardRef(({
  label,
  placeholder = 'Sélectionner...',
  options = [],
  size = 'md',
  error,
  hint,
  required = false,
  disabled = false,
  className,
  containerClassName,
  ...props
}, ref) => {
  const id = useId();
  const [focused, setFocused] = useState(false);
  
  const containerClasses = cn(
    'los-select',
    `los-select--${size}`,
    error && 'los-select--error',
    disabled && 'los-select--disabled',
    focused && 'los-select--focused',
    containerClassName
  );
  
  return (
    <div className={containerClasses}>
      {label && (
        <label htmlFor={id} className="los-select__label">
          {label}
          {required && <span className="los-select__required">*</span>}
        </label>
      )}
      <div className="los-select__wrapper">
        <select
          ref={ref}
          id={id}
          disabled={disabled}
          required={required}
          className={cn('los-select__input', className)}
          onFocus={() => setFocused(true)}
          onBlur={() => setFocused(false)}
          aria-invalid={!!error}
          {...props}
        >
          {placeholder && (
            <option value="" disabled>
              {placeholder}
            </option>
          )}
          {options.map((opt) => (
            <option key={opt.value} value={opt.value} disabled={opt.disabled}>
              {opt.label}
            </option>
          ))}
        </select>
        <span className="los-select__chevron">
          <ChevronDown size={18} />
        </span>
      </div>
      {error && (
        <p className="los-select__error" role="alert">
          {error}
        </p>
      )}
      {hint && !error && (
        <p className="los-select__hint">
          {hint}
        </p>
      )}
    </div>
  );
});

Select.displayName = 'Select';
