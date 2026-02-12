/**
 * Utility: cn (classNames)
 * Merge class names conditionally
 */
export function cn(...classes) {
  return classes.filter(Boolean).join(' ');
}
