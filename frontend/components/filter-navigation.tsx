'use client';

import { useEffect, useRef, useTransition } from 'react';
import { useLinkStatus } from 'next/link';
import { useRouter } from 'next/navigation';

/**
 * Listing filters apply in place: the GET form is sent through the router without scrolling, so
 * changing a filter (e.g. Diamante → Esmeralda) no longer reloads the page and jumps to the top.
 * Without JavaScript the plain form keeps working.
 */
export function FilterNavigation() {
  const router = useRouter();
  const [pending, startTransition] = useTransition();
  const wasPending = useRef(false);

  useEffect(() => {
    const results = document.querySelector<HTMLElement>('.listing-results');
    results?.toggleAttribute('data-pending', pending);
    // Once the new results are in, bring them into view only if they are above the screen.
    if (wasPending.current && !pending && results) {
      const header = document.querySelector('.site-header')?.getBoundingClientRect().height ?? 0;
      if (results.getBoundingClientRect().top < header) {
        const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
        window.scrollTo({ top: window.scrollY + results.getBoundingClientRect().top - header - 16, behavior: reduce ? 'instant' : 'smooth' });
      }
    }
    wasPending.current = pending;
  }, [pending]);

  useEffect(() => {
    const submit = (event: SubmitEvent) => {
      const form = event.target;
      if (!(form instanceof HTMLFormElement) || !form.matches('.filter-form') || form.method.toLowerCase() !== 'get') return;
      event.preventDefault();
      const query = new URLSearchParams([...new FormData(form)].filter((entry): entry is [string, string] => typeof entry[1] === 'string')).toString();
      const action = new URL(form.action, location.href);
      startTransition(() => router.push(`${action.pathname}${query ? `?${query}` : ''}`, { scroll: false }));
    };
    document.addEventListener('submit', submit);
    return () => document.removeEventListener('submit', submit);
  }, [router]);
  return null;
}

/** Inside a filter link (the stone capsules on the category cover): dims the results while they load. */
export function FilterLinkPending() {
  const { pending } = useLinkStatus();
  useEffect(() => {
    if (!pending) return;
    const results = document.querySelector('.listing-results');
    results?.setAttribute('data-pending', '');
    return () => results?.removeAttribute('data-pending');
  }, [pending]);
  return null;
}
