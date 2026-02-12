/**
 * Component: Table
 * Data table with sorting, selection
 */
import React, { useState, useMemo } from 'react';
import { ChevronUp, ChevronDown, ChevronsUpDown } from 'lucide-react';
import { cn } from '../utils/cn';
import './Table.css';

export const Table = ({
  columns,
  data,
  sortable = false,
  selectable = false,
  selectedIds = [],
  onSelectionChange,
  onRowClick,
  emptyMessage = 'Aucune donnée',
  loading = false,
  className,
  ...props
}) => {
  const [sortConfig, setSortConfig] = useState({ key: null, direction: 'asc' });
  
  const handleSort = (key) => {
    if (!sortable) return;
    
    setSortConfig(prev => ({
      key,
      direction: prev.key === key && prev.direction === 'asc' ? 'desc' : 'asc'
    }));
  };
  
  const sortedData = useMemo(() => {
    if (!sortConfig.key) return data;
    
    return [...data].sort((a, b) => {
      const aVal = a[sortConfig.key];
      const bVal = b[sortConfig.key];
      
      if (aVal === bVal) return 0;
      if (aVal === null || aVal === undefined) return 1;
      if (bVal === null || bVal === undefined) return -1;
      
      const comparison = aVal < bVal ? -1 : 1;
      return sortConfig.direction === 'asc' ? comparison : -comparison;
    });
  }, [data, sortConfig]);
  
  const handleSelectAll = (checked) => {
    if (onSelectionChange) {
      onSelectionChange(checked ? data.map(row => row.id) : []);
    }
  };
  
  const handleSelectRow = (id, checked) => {
    if (onSelectionChange) {
      onSelectionChange(
        checked 
          ? [...selectedIds, id]
          : selectedIds.filter(i => i !== id)
      );
    }
  };
  
  const allSelected = data.length > 0 && selectedIds.length === data.length;
  const someSelected = selectedIds.length > 0 && !allSelected;
  
  const SortIcon = ({ columnKey }) => {
    if (sortConfig.key !== columnKey) {
      return <ChevronsUpDown size={14} className="los-table__sort-icon--inactive" />;
    }
    return sortConfig.direction === 'asc' 
      ? <ChevronUp size={14} className="los-table__sort-icon--active" />
      : <ChevronDown size={14} className="los-table__sort-icon--active" />;
  };
  
  return (
    <div className={cn('los-table-container', className)} {...props}>
      <table className="los-table">
        <thead className="los-table__head">
          <tr>
            {selectable && (
              <th className="los-table__th los-table__th--checkbox">
                <input
                  type="checkbox"
                  checked={allSelected}
                  ref={el => el && (el.indeterminate = someSelected)}
                  onChange={(e) => handleSelectAll(e.target.checked)}
                  className="los-table__checkbox"
                />
              </th>
            )}
            {columns.map((col) => (
              <th
                key={col.key}
                className={cn(
                  'los-table__th',
                  col.sortable !== false && sortable && 'los-table__th--sortable',
                  col.align && `los-table__th--${col.align}`
                )}
                style={{ width: col.width }}
                onClick={() => col.sortable !== false && handleSort(col.key)}
              >
                <span className="los-table__th-content">
                  {col.label}
                  {sortable && col.sortable !== false && (
                    <SortIcon columnKey={col.key} />
                  )}
                </span>
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="los-table__body">
          {loading ? (
            <tr>
              <td colSpan={columns.length + (selectable ? 1 : 0)} className="los-table__loading">
                <div className="los-table__spinner" />
              </td>
            </tr>
          ) : sortedData.length === 0 ? (
            <tr>
              <td colSpan={columns.length + (selectable ? 1 : 0)} className="los-table__empty">
                {emptyMessage}
              </td>
            </tr>
          ) : (
            sortedData.map((row) => (
              <tr
                key={row.id}
                className={cn(
                  'los-table__row',
                  selectedIds.includes(row.id) && 'los-table__row--selected',
                  onRowClick && 'los-table__row--clickable'
                )}
                onClick={() => onRowClick?.(row)}
              >
                {selectable && (
                  <td className="los-table__td los-table__td--checkbox">
                    <input
                      type="checkbox"
                      checked={selectedIds.includes(row.id)}
                      onChange={(e) => handleSelectRow(row.id, e.target.checked)}
                      onClick={(e) => e.stopPropagation()}
                      className="los-table__checkbox"
                    />
                  </td>
                )}
                {columns.map((col) => (
                  <td
                    key={col.key}
                    className={cn(
                      'los-table__td',
                      col.align && `los-table__td--${col.align}`
                    )}
                  >
                    {col.render 
                      ? col.render(row[col.key], row)
                      : row[col.key] ?? '-'
                    }
                  </td>
                ))}
              </tr>
            ))
          )}
        </tbody>
      </table>
    </div>
  );
};
