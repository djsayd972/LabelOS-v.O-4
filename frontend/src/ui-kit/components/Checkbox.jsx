/**
 * Component: Checkbox
 * Toggle input
 */
import React, { useId } from 'react';
import { Check, Minus } from 'lucide-react';
import { cn } from '../utils/cn';
import './Checkbox.css';

export const Checkbox = React.forwardRef(({
  label,
  checked = false,
  indeterminate = false,
  disabled = false,
  size = 'md',
  className,
  onChange,
  ...props
}, ref) => {
  const id = useId();
  
  return (
    <label 
      className={cn(
        'los-checkbox',
        `los-checkbox--${size}`,
        disabled && 'los-checkbox--disabled',
        className
      )}
      htmlFor={id}
    >
      <input
        ref={ref}
        id={id}
        type="checkbox"
        checked={checked}
        disabled={disabled}
        onChange={onChange}
        className="los-checkbox__input"
        {...props}
      />
      <span className={cn(
        'los-checkbox__box',
        (checked || indeterminate) && 'los-checkbox__box--checked'
      )}>
        {checked && <Check size={12} strokeWidth={3} />}
        {indeterminate && !checked && <Minus size={12} strokeWidth={3} />}
      </span>
      {label && <span className="los-checkbox__label">{label}</span>}
    </label>
  );
});

Checkbox.displayName = 'Checkbox';
