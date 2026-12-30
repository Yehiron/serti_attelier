/*
 * Loaded synchronously in the admin <head> (UNFOLD["SCRIPTS"]) before anything is painted.
 * Inter, the title serif and the Material Symbols icon font used to arrive after the first paint, so headers,
 * tabs and icons jumped on every navigation (icon ligatures render as wide words until the
 * font loads). The page stays hidden until those fonts are ready (cached: a few ms; capped);
 * meanwhile the browser keeps showing the previous page.
 */
(() => {
  'use strict';
  const root = document.documentElement;
  const fonts = document.fonts;
  if (!fonts || !fonts.load) return;
  const faces = ['400 1em Inter', '500 1em Inter', '600 1em Inter', '700 1em Inter', '24px "Material Symbols Outlined"'];
  // A missing glyph source must never keep the page hidden.
  const MAX_WAIT_MS = 800;
  let shown = false;
  const show = () => {
    if (shown) return;
    shown = true;
    root.style.removeProperty('visibility');
  };
  root.style.visibility = 'hidden';
  // The title serif is declared by panel.css, which is parsed after this script.
  const parsed = new Promise(done => document.addEventListener('DOMContentLoaded', done, {once: true}));
  const serif = parsed.then(() => fonts.load('600 1em "SERTI Serif"'));
  Promise.all([serif, ...faces.map(face => fonts.load(face))]).then(show, show);
  setTimeout(show, MAX_WAIT_MS);
})();
