/**
 * Component: Stat
 * KPI display card
 */
import React from 'react';
import { TrendingUp, TrendingDown, Minus } from 'lucide-react';
import { cn } from '../utils/cn';
import './Stat.css';

export const Stat = ({
  label,
  value,
  previousValue,
  trend,
  trendLabel,
  icon,
  size = 'md',
  className,
  ...props
}) => {
  // Calculate trend if previousValue provided
  let calculatedTrend = trend;
  if (previousValue !== undefined && !trend) {
    const diff = ((value - previousValue) / previousValue) * 100;
    calculatedTrend = diff > 0 ? 'up' : diff < 0 ? 'down' : 'neutral';
  }
  
  const TrendIcon = calculatedTrend === 'up' ? TrendingUp 
    : calculatedTrend === 'down' ? TrendingDown 
    : Minus;
  
  return (
    <div className={cn('los-stat', `los-stat--${size}`, className)} {...props}>
      <div className="los-stat__header">
        <span className="los-stat__label">{label}</span>
        {icon && <span className="los-stat__icon">{icon}</span>}
      </div>
      <div className="los-stat__value">{value}</div>
      {(calculatedTrend || trendLabel) && (
        <div className={cn('los-stat__trend', calculatedTrend && `los-stat__trend--${calculatedTrend}`)}>
          {calculatedTrend && <TrendIcon size={14} />}
          <span>{trendLabel || (previousValue !== undefined ? `vs ${previousValue}` : '')}</span>
        </div>
      )}
    </div>
  );
};
