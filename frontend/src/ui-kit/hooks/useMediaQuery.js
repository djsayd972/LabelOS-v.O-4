/**
 * Hook: useMediaQuery
 * Responsive design helper
 */
import { useState, useEffect } from 'react';

const breakpoints = {
  sm: '640px',
  md: '768px',
  lg: '1024px',
  xl: '1280px',
  '2xl': '1440px'
};

export function useMediaQuery(query) {
  // Handle breakpoint shortcuts
  const resolvedQuery = breakpoints[query] 
    ? `(min-width: ${breakpoints[query]})`
    : query;
  
  const [matches, setMatches] = useState(() => {
    if (typeof window === 'undefined') return false;
    return window.matchMedia(resolvedQuery).matches;
  });
  
  useEffect(() => {
    if (typeof window === 'undefined') return;
    
    const mediaQuery = window.matchMedia(resolvedQuery);
    setMatches(mediaQuery.matches);
    
    const handler = (event) => setMatches(event.matches);
    
    mediaQuery.addEventListener('change', handler);
    return () => mediaQuery.removeEventListener('change', handler);
  }, [resolvedQuery]);
  
  return matches;
}

// Convenience hooks
export function useIsMobile() {
  return !useMediaQuery('md');
}

export function useIsDesktop() {
  return useMediaQuery('lg');
}
