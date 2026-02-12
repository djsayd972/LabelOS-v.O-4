/**
 * Component: TextField
 * Text input with label and validation
 */
import React, { useState, useId } from 'react';
import { cn } from '../utils/cn';
import './TextField.css';

export const TextField = React.forwardRef(({
  label,
  placeholder,
  type = 'text',
  size = 'md',
  error,
  hint,
  required = false,
  disabled = false,
  readOnly = false,
  icon,
  suffix,
  className,
  containerClassName,
  ...props
}, ref) => {
  const id = useId();
  const [focused, setFocused] = useState(false);
  
  const containerClasses = cn(
    'los-textfield',
    `los-textfield--${size}`,
    error && 'los-textfield--error',
    disabled && 'los-textfield--disabled',
    focused && 'los-textfield--focused',
    containerClassName
  );
  
  return (
    <div className={containerClasses}>
      {label && (
        <label htmlFor={id} className="los-textfield__label">
          {label}
          {required && <span className="los-textfield__required">*</span>}
        </label>
      )}
      <div className="los-textfield__wrapper">
        {icon && (
          <span className="los-textfield__icon">{icon}</span>
        )}
        <input
          ref={ref}
          id={id}
          type={type}
          placeholder={placeholder}
          disabled={disabled}
          readOnly={readOnly}
          required={required}
          className={cn('los-textfield__input', className)}
          onFocus={() => setFocused(true)}
          onBlur={() => setFocused(false)}
          aria-invalid={!!error}
          aria-describedby={error ? `${id}-error` : hint ? `${id}-hint` : undefined}
          {...props}
        />
        {suffix && (
          <span className="los-textfield__suffix">{suffix}</span>
        )}
      </div>
      {error && (
        <p id={`${id}-error`} className="los-textfield__error" role="alert">
          {error}
        </p>
      )}
      {hint && !error && (
        <p id={`${id}-hint`} className="los-textfield__hint">
          {hint}
        </p>
      )}
    </div>
  );
});

TextField.displayName = 'TextField';
