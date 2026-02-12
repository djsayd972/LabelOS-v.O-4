/**
 * Component: CurrencyField
 * Currency input with formatting
 */
import React, { useState, useId } from 'react';
import { cn } from '../utils/cn';
import './CurrencyField.css';

export const CurrencyField = React.forwardRef(({
  label,
  value,
  onChange,
  currency = 'EUR',
  size = 'md',
  error,
  required = false,
  disabled = false,
  min,
  max,
  className,
  ...props
}, ref) => {
  const id = useId();
  const [focused, setFocused] = useState(false);
  
  const currencySymbols = {
    EUR: '€',
    USD: '$',
    GBP: '£'
  };
  
  const handleChange = (e) => {
    const raw = e.target.value.replace(/[^0-9.,]/g, '').replace(',', '.');
    const num = parseFloat(raw) || 0;
    onChange?.(num);
  };
  
  const displayValue = focused 
    ? value?.toString() || ''
    : value?.toLocaleString('fr-FR', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) || '';
  
  return (
    <div className={cn('los-currency', `los-currency--${size}`, error && 'los-currency--error', className)}>
      {label && (
        <label htmlFor={id} className="los-currency__label">
          {label}
          {required && <span className="los-currency__required">*</span>}
        </label>
      )}
      <div className="los-currency__wrapper">
        <span className="los-currency__symbol">{currencySymbols[currency] || currency}</span>
        <input
          ref={ref}
          id={id}
          type="text"
          inputMode="decimal"
          value={displayValue}
          onChange={handleChange}
          onFocus={() => setFocused(true)}
          onBlur={() => setFocused(false)}
          disabled={disabled}
          required={required}
          className="los-currency__input"
          {...props}
        />
      </div>
      {error && <p className="los-currency__error">{error}</p>}
    </div>
  );
});

CurrencyField.displayName = 'CurrencyField';
