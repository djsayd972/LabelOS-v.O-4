/**
 * Component: DatePicker
 * Date selection input
 */
import React, { useId } from 'react';
import { Calendar } from 'lucide-react';
import { cn } from '../utils/cn';
import './DatePicker.css';

export const DatePicker = React.forwardRef(({
  label,
  value,
  onChange,
  min,
  max,
  size = 'md',
  error,
  required = false,
  disabled = false,
  className,
  ...props
}, ref) => {
  const id = useId();
  
  return (
    <div className={cn('los-datepicker', `los-datepicker--${size}`, error && 'los-datepicker--error', className)}>
      {label && (
        <label htmlFor={id} className="los-datepicker__label">
          {label}
          {required && <span className="los-datepicker__required">*</span>}
        </label>
      )}
      <div className="los-datepicker__wrapper">
        <Calendar size={18} className="los-datepicker__icon" />
        <input
          ref={ref}
          id={id}
          type="date"
          value={value}
          onChange={(e) => onChange?.(e.target.value)}
          min={min}
          max={max}
          disabled={disabled}
          required={required}
          className="los-datepicker__input"
          {...props}
        />
      </div>
      {error && <p className="los-datepicker__error">{error}</p>}
    </div>
  );
});

DatePicker.displayName = 'DatePicker';
