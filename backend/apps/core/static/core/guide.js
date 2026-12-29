(() => {
  'use strict';
  const guide = document.querySelector('[data-guide]');
  if (!guide) return;
  const topics = [...guide.querySelectorAll('[data-guide-topic]')];
  const search = guide.querySelector('[data-guide-search]'), input = search.querySelector('input'), count = search.querySelector('[data-guide-count]');
  const index = guide.querySelector('.gu-index'), print = guide.querySelector('[data-guide-print]');
  const plain = text => text.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  const texts = new Map(topics.map(topic => [topic, plain(topic.textContent)]));
  search.hidden = print.hidden = false;

  const openHash = () => {
    const topic = topics.find(item => `#${item.id}` === location.hash);
    if (topic) { topic.open = true; topic.scrollIntoView({ block: 'start' }); }
  };
  index.addEventListener('click', event => {
    const link = event.target.closest('a[href^="#"]');
    if (link && link.getAttribute('href') === location.hash) openHash();
  });
  window.addEventListener('hashchange', openHash);
  openHash();

  input.addEventListener('input', () => {
    const words = plain(input.value).split(/\s+/).filter(word => word.length > 1);
    let shown = 0;
    topics.forEach(topic => {
      const match = words.every(word => texts.get(topic).includes(word));
      topic.hidden = !match; shown += match;
    });
    guide.querySelectorAll('[data-guide-chapter]').forEach(chapter => { chapter.hidden = !chapter.querySelector('[data-guide-topic]:not([hidden])'); });
    index.hidden = words.length > 0;
    count.textContent = !words.length ? '' : shown === 0 ? 'No encontramos ese tema. Prueba con otra palabra.' : shown === 1 ? '1 tema' : `${shown} temas`;
  });

  // Paper has no clicks: print every topic open, then restore what was open.
  let closed = [];
  window.addEventListener('beforeprint', () => {
    closed = topics.filter(topic => !topic.open); topics.forEach(topic => { topic.open = true; });
  });
  window.addEventListener('afterprint', () => { closed.forEach(topic => { topic.open = false; }); closed = []; });
  print.addEventListener('click', async () => {
    const images = [...guide.querySelectorAll('img')];
    topics.forEach(topic => { if (!topic.open) { closed.push(topic); topic.open = true; } });
    const pending = closed; print.disabled = true;
    images.forEach(image => { image.loading = 'eager'; });
    await Promise.all(images.map(image => image.decode().catch(() => {})));
    print.disabled = false; window.print();
    pending.forEach(topic => { topic.open = false; }); closed = [];
  });
})();
