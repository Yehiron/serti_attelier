'use client';

import { useEffect } from 'react';
import { installScrollReveal } from '@/lib/scroll-reveal';

let mounted = 0;
let uninstall: (() => void) | undefined;

/**
 * Render inside every page that has reveal targets, never in the layout. React runs this effect
 * only after the page's own Suspense boundary (e.g. `loading.tsx`) is hydrated and committed, so
 * the reveal never edits class/style of markup React is still hydrating (hydration mismatch).
 * Several instances share one observer for the document.
 */
export function ScrollReveal() {
  useEffect(() => {
    if (mounted++ === 0) uninstall = installScrollReveal(document, window);
    return () => {
      if (--mounted === 0) { uninstall?.(); uninstall = undefined; }
    };
  }, []);
  return null;
}
