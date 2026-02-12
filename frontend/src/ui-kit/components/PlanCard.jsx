/**
 * Component: PlanCard
 * Subscription plan display
 */
import React from 'react';
import { Check } from 'lucide-react';
import { cn } from '../utils/cn';
import { Button } from './Button';
import './PlanCard.css';

export const PlanCard = ({
  name,
  price,
  period = '/mois',
  description,
  features = [],
  highlighted = false,
  current = false,
  onSelect,
  disabled = false,
  className,
  ...props
}) => {
  return (
    <div 
      className={cn(
        'los-plan-card',
        highlighted && 'los-plan-card--highlighted',
        current && 'los-plan-card--current',
        className
      )} 
      {...props}
    >
      {highlighted && (
        <div className="los-plan-card__badge">Recommandé</div>
      )}
      
      <div className="los-plan-card__header">
        <h3 className="los-plan-card__name">{name}</h3>
        <div className="los-plan-card__price">
          <span className="los-plan-card__amount">{price}</span>
          <span className="los-plan-card__period">{period}</span>
        </div>
        {description && (
          <p className="los-plan-card__description">{description}</p>
        )}
      </div>
      
      <ul className="los-plan-card__features">
        {features.map((feature, index) => (
          <li key={index} className="los-plan-card__feature">
            <Check size={16} />
            <span>{feature}</span>
          </li>
        ))}
      </ul>
      
      <div className="los-plan-card__action">
        <Button
          variant={current ? 'secondary' : highlighted ? 'primary' : 'secondary'}
          fullWidth
          onClick={onSelect}
          disabled={disabled || current}
        >
          {current ? 'Plan actuel' : 'Sélectionner'}
        </Button>
      </div>
    </div>
  );
};
