/**
 * Hook: useKeyPress
 * Detect specific key presses
 */
import { useEffect, useCallback } from 'react';

export function useKeyPress(targetKey, handler, options = {}) {
  const { ctrl = false, shift = false, alt = false, enabled = true } = options;
  
  const handleKeyDown = useCallback((event) => {
    if (!enabled) return;
    
    const matchesKey = event.key === targetKey || event.code === targetKey;
    const matchesCtrl = ctrl ? event.ctrlKey || event.metaKey : true;
    const matchesShift = shift ? event.shiftKey : true;
    const matchesAlt = alt ? event.altKey : true;
    
    if (matchesKey && matchesCtrl && matchesShift && matchesAlt) {
      event.preventDefault();
      handler(event);
    }
  }, [targetKey, handler, ctrl, shift, alt, enabled]);
  
  useEffect(() => {
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [handleKeyDown]);
}
