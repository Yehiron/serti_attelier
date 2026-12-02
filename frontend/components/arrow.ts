import { createElement as h } from 'react';

/**
 * Thin horizontal arrow for text links, drawn like the carousel arrows. It replaces the «↗»
 * glyph, which iOS renders as an emoji-like icon. Decorative: the link text carries the meaning.
 */
export function Arrow({ back = false }: { back?: boolean }) {
  return h('svg', { className: back ? 'link-arrow link-arrow--back' : 'link-arrow', viewBox: '0 0 26 10', 'aria-hidden': true, focusable: 'false' },
    h('path', { d: back ? 'M25 5H2M6 1 2 5l4 4' : 'M1 5h23M20 1l4 4-4 4' }));
}
