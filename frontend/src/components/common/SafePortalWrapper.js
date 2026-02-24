/**
 * SafePortalWrapper - Prevents "removeChild" errors in React
 * 
 * This wrapper ensures components that render conditionally (like modals,
 * toasts, floating chat) are mounted in a stable way that avoids DOM
 * manipulation conflicts, especially with React StrictMode.
 */
import { useState, useEffect, useRef, useCallback } from 'react';
import { createPortal } from 'react-dom';

/**
 * SafeMount - Only renders children after initial mount is complete
 * This prevents hydration mismatches and DOM manipulation conflicts
 */
export const SafeMount = ({ children, delay = 0 }) => {
  const [mounted, setMounted] = useState(false);
  const mountedRef = useRef(false);
  
  useEffect(() => {
    mountedRef.current = true;
    
    if (delay > 0) {
      const timer = setTimeout(() => {
        if (mountedRef.current) {
          setMounted(true);
        }
      }, delay);
      return () => {
        clearTimeout(timer);
        mountedRef.current = false;
      };
    } else {
      // Use requestAnimationFrame for next frame rendering
      const frame = requestAnimationFrame(() => {
        if (mountedRef.current) {
          setMounted(true);
        }
      });
      return () => {
        cancelAnimationFrame(frame);
        mountedRef.current = false;
      };
    }
  }, [delay]);
  
  if (!mounted) return null;
  return children;
};

/**
 * SafePortal - Creates a stable portal container that won't cause removeChild errors
 */
export const SafePortal = ({ children, containerId = 'portal-root' }) => {
  const [container, setContainer] = useState(null);
  const containerRef = useRef(null);
  
  useEffect(() => {
    let element = document.getElementById(containerId);
    
    if (!element) {
      element = document.createElement('div');
      element.id = containerId;
      element.setAttribute('data-portal', 'true');
      document.body.appendChild(element);
    }
    
    containerRef.current = element;
    setContainer(element);
    
    // Cleanup only removes if we created it and it's empty
    return () => {
      // Don't remove the container on unmount - this causes the removeChild error
      // Just let it persist, it's harmless
    };
  }, [containerId]);
  
  if (!container) return null;
  return createPortal(children, container);
};

/**
 * SafeConditionalRender - Wraps conditional content to prevent mount/unmount conflicts
 */
export const SafeConditionalRender = ({ show, children, exitDelay = 100 }) => {
  const [shouldRender, setShouldRender] = useState(show);
  const [isVisible, setIsVisible] = useState(show);
  
  useEffect(() => {
    if (show) {
      setShouldRender(true);
      // Small delay to ensure DOM is ready
      requestAnimationFrame(() => setIsVisible(true));
    } else {
      setIsVisible(false);
      // Delay removal to allow exit animations
      const timer = setTimeout(() => setShouldRender(false), exitDelay);
      return () => clearTimeout(timer);
    }
  }, [show, exitDelay]);
  
  if (!shouldRender) return null;
  
  return (
    <div style={{ opacity: isVisible ? 1 : 0, transition: 'opacity 0.1s' }}>
      {children}
    </div>
  );
};

export default SafeMount;
