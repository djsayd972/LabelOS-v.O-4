/**
 * Component: FilterBar
 * Search and filter controls
 */
import React from 'react';
import { Search, Filter, X } from 'lucide-react';
import { cn } from '../utils/cn';
import './FilterBar.css';

export const FilterBar = ({
  searchValue,
  onSearchChange,
  searchPlaceholder = 'Rechercher...',
  filters,
  activeFilters = [],
  onFilterChange,
  onClearFilters,
  actions,
  className,
  ...props
}) => {
  const hasActiveFilters = activeFilters.length > 0;
  
  return (
    <div className={cn('los-filter-bar', className)} {...props}>
      <div className="los-filter-bar__search">
        <Search size={18} className="los-filter-bar__search-icon" />
        <input
          type="text"
          value={searchValue}
          onChange={(e) => onSearchChange?.(e.target.value)}
          placeholder={searchPlaceholder}
          className="los-filter-bar__search-input"
        />
        {searchValue && (
          <button 
            className="los-filter-bar__search-clear"
            onClick={() => onSearchChange?.('')}
            aria-label="Effacer"
          >
            <X size={16} />
          </button>
        )}
      </div>
      
      {filters && filters.length > 0 && (
        <div className="los-filter-bar__filters">
          {filters.map((filter) => (
            <select
              key={filter.key}
              value={activeFilters.find(f => f.key === filter.key)?.value || ''}
              onChange={(e) => onFilterChange?.(filter.key, e.target.value)}
              className="los-filter-bar__filter-select"
            >
              <option value="">{filter.label}</option>
              {filter.options.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          ))}
          
          {hasActiveFilters && (
            <button className="los-filter-bar__clear" onClick={onClearFilters}>
              <X size={14} />
              Effacer filtres
            </button>
          )}
        </div>
      )}
      
      {actions && (
        <div className="los-filter-bar__actions">
          {actions}
        </div>
      )}
    </div>
  );
};
