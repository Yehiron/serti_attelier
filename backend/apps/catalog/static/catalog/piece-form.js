/* «Agregar joya»: four steps, a draft that saves itself, and photos that upload one by one. */
(() => {
  'use strict';
  const root = document.querySelector('[data-piece-form]');
  if (!root) return;
  document.documentElement.classList.add('sp-has-actionbar');
  const config = JSON.parse(document.getElementById('pf-config').textContent);
  const form = document.getElementById('piece_form');
  const $ = (selector, scope = document) => scope.querySelector(selector);
  const $$ = (selector, scope = document) => [...scope.querySelectorAll(selector)];
  const csrf = () => $('[name=csrfmiddlewaretoken]', form).value;
  const draft = config.status === 'draft';
  const MAX_PHOTO = 25 * 1024 * 1024, MAX_VIDEO = 150 * 1024 * 1024;
  let state = config.state, version = state.version || '';

  const icon = name => { const el = document.createElement('span'); el.className = 'material-symbols-outlined'; el.setAttribute('aria-hidden', 'true'); el.textContent = name; return el; };
  const make = (tag, className, text) => { const el = document.createElement(tag); if (className) el.className = className; if (text) el.textContent = text; return el; };
  const endpoint = (name, image) => {
    let url = config.urls[name].replace(config.placeholder, String(config.id));
    if (image !== undefined) url = url.replace('/0/', `/${image}/`);
    return url;
  };

  /* ---- Talking to the server ---- */
  class Failure extends Error { constructor(message, status, data) { super(message); this.status = status; this.data = data || {}; } }
  async function read(response) {
    if (response.redirected || response.status === 403 || !(response.headers.get('content-type') || '').includes('json')) {
      if (response.status >= 500) throw new Failure('Algo falló de nuestro lado. Inténtalo de nuevo en un momento.', response.status);
      throw new Failure(response.status === 413 ? 'El archivo es demasiado pesado.' : 'Tu sesión se cerró o no tienes permiso. Abre el panel en otra pestaña, entra de nuevo y vuelve aquí: lo escrito sigue en esta pantalla.', response.status || 403);
    }
    const data = await response.json();
    if (!response.ok) throw new Failure(data.error || 'No se pudo guardar. Revisa lo que está marcado.', response.status, data);
    return data;
  }
  async function send(url, body, headers = {}, again = false) {
    let response;
    try {
      response = await fetch(url, {method: body === undefined ? 'GET' : 'POST', body, credentials: 'same-origin', headers: {Accept: 'application/json', 'X-CSRFToken': csrf(), ...headers}});
    } catch { throw new Failure('No hay conexión con el panel.', 0); }
    // The page outlived its session: if the person is signed in again, the same request goes through.
    if (!again && (response.redirected || response.status === 403) && await window.SertiRenew?.()) {
      if (body instanceof FormData && body.has('csrfmiddlewaretoken')) body.set('csrfmiddlewaretoken', csrf());
      return send(url, body, headers, true);
    }
    return read(response);
  }

  /* ---- The draft is created with the first photo or the first word ---- */
  let starting = null;
  function ensurePiece() {
    if (config.id) return Promise.resolve();
    starting ||= send(config.start, new FormData()).then(data => {
      config.id = data.id; version = data.version; state = data;
      history.replaceState(null, '', data.change_url + location.hash);
      for (const [name, value] of Object.entries({sku: data.sku})) if (form.elements[name] && !form.elements[name].value) form.elements[name].value = value;
    }).finally(() => { starting = null; });
    return starting;
  }

  /* ---- Saving ---- */
  const saved = $('[data-saved]');
  const say = (text, tone = '') => { saved.textContent = text; saved.dataset.tone = tone; };
  let dirty = false, timer = 0, running = null, changes = 0, submitting = false, stopped = false;
  function mark() {
    dirty = true; changes += 1; preview();
    if (!draft) { say('Tienes cambios sin guardar'); return; }
    if (stopped) return;
    say('Guardando…'); clearTimeout(timer); timer = setTimeout(save, 900);
  }
  function showErrors(errors) {
    $$('[data-error]', form).forEach(el => {
      const text = (errors[el.dataset.error] || []).join(' '), input = form.elements[el.dataset.error];
      el.textContent = text;
      if (input?.setAttribute) { if (text) input.setAttribute('aria-invalid', 'true'); else input.removeAttribute('aria-invalid'); }
    });
    const general = $('[data-form-error]'); general.textContent = (errors.__all__ || []).join(' '); general.hidden = !general.textContent;
    markSteps();
  }
  async function save() {
    clearTimeout(timer);
    if (running) { await running; if (dirty) return save(); return true; }
    if (!dirty) return true;
    running = (async () => {
      const seen = changes;
      try {
        await ensurePiece();
        const body = new FormData(form); body.set('version', version);
        const data = await send(endpoint('autosave'), body);
        version = data.version;
        for (const name of ['sku', 'slug_es', 'slug_en']) if (form.elements[name] && document.activeElement !== form.elements[name]) form.elements[name].value = data[name] || '';
        update(data);
        showErrors(data.errors || {});
        if (seen === changes) dirty = false;
        const wrong = Object.keys(data.errors || {}).length;
        say(wrong ? 'Guardado, menos lo que está en rojo' : `Borrador guardado a las ${new Date().toLocaleTimeString('es-CO', {hour: 'numeric', minute: '2-digit'})}`, wrong ? 'bad' : 'ok');
        return !wrong;
      } catch (error) {
        if (error.data.errors) { showErrors(error.data.errors); say('No se guardó: revisa lo que está en rojo', 'bad'); return false; }
        if (error.data.stale || error.status === 409) { stopped = true; const box = $('[data-form-error]'); box.textContent = error.message; box.hidden = false; }
        say(error.status === 0 ? 'Sin conexión. Lo escrito sigue aquí y lo intentaremos de nuevo.' : error.message, 'bad');
        if (!stopped) { clearTimeout(timer); timer = setTimeout(save, 8000); }
        return false;
      } finally { running = null; }
    })();
    return running;
  }
  addEventListener('online', () => { if (dirty && draft) save(); });
  form.addEventListener('input', event => { if (event.target.name) mark(); });
  form.addEventListener('change', event => { if (event.target.matches('select,[type=checkbox]') && event.target.name) mark(); });
  addEventListener('beforeunload', event => { if (((dirty && !submitting) || uploads) && !stopped) { event.preventDefault(); event.returnValue = ''; } });
  form.addEventListener('submit', event => {
    if (draft) { event.preventDefault(); save(); return; }
    if (submitting) { event.preventDefault(); return; }
    submitting = true; say('Guardando…');
    setTimeout(() => $$('[type=submit]', form).forEach(button => { button.disabled = true; }));
  });
  addEventListener('pageshow', event => { if (event.persisted) { submitting = false; $$('[type=submit]', form).forEach(button => { button.disabled = false; }); } });

  /* ---- Steps ---- */
  const panels = $$('[data-panel]'), ids = panels.map(panel => panel.dataset.panel), tabs = $$('[data-step]');
  let current = ids[0];
  function stepOfMissing(text) {
    if (/foto/.test(text)) return 'fotos';
    return /precio|dirección/.test(text) ? 'precio' : 'informacion';
  }
  function markSteps() {
    tabs.forEach(tab => {
      const panel = $(`[data-panel="${tab.dataset.step}"]`);
      const wrong = $$('[data-error]', panel).some(el => el.textContent.trim());
      const pending = draft && (state.missing || []).some(text => stepOfMissing(text) === tab.dataset.step);
      const done = !wrong && !pending && (!draft || tab.dataset.step !== 'caracteristicas' || Boolean($('input[type=checkbox]:checked', panel)));
      tab.dataset.state = wrong ? 'wrong' : draft && done ? 'done' : '';
      $('[data-step-state]', tab).textContent = wrong ? ' (hay algo por corregir)' : draft && done ? ' (listo)' : draft && pending ? ' (falta algo)' : '';
    });
  }
  function go(id, focus = true) {
    if (!ids.includes(id)) id = ids[0];
    current = id;
    panels.forEach(panel => { panel.hidden = panel.dataset.panel !== id; });
    tabs.forEach(tab => { if (tab.dataset.step === id) tab.setAttribute('aria-current', 'step'); else tab.removeAttribute('aria-current'); });
    const index = ids.indexOf(id), last = index === ids.length - 1;
    $('[data-prev]').disabled = index === 0;
    const next = $('[data-next]'), publish = $('[data-publish]');
    next.hidden = last; if (publish) publish.hidden = !last;
    history.replaceState(null, '', `${location.pathname}${location.search}#${id}`);
    if (focus) { $('h2', panels[index]).focus({preventScroll: true}); scrollTo({top: Math.max(0, root.offsetTop - 80)}); }
    preview();
  }
  tabs.forEach(tab => tab.addEventListener('click', () => go(tab.dataset.step)));
  $('[data-prev]').addEventListener('click', () => go(ids[ids.indexOf(current) - 1]));
  $('[data-next]').addEventListener('click', () => { if (draft && dirty) save(); go(ids[ids.indexOf(current) + 1]); });
  addEventListener('hashchange', () => { if (ids.includes(location.hash.slice(1))) go(location.hash.slice(1)); });
  $('[data-later]')?.addEventListener('click', async () => {
    if (uploads) { say('Espera a que terminen de subir las fotos'); return; }
    if (dirty && !(await save()) && !confirmLeave()) return;
    submitting = true; location.href = config.list;
  });
  const confirmLeave = () => { const wrong = $('[data-error]:not(:empty)', form); if (wrong) go(wrong.closest('[data-panel]').dataset.panel); return false; };

  /* ---- Which features matter for this kind of jewel ---- */
  const kinds = [[/anillo|argolla|solitario|sortija/, ['ring_size']], [/cadena|collar|gargantilla|pulsera|brazalete|tobillera/, ['length_mm']], [/arete|topo|candonga|dije|pendiente|broche|prendedor/, ['dimensions_mm']]];
  const category = form.elements.category, features = $('[data-features]'), other = $('[data-other]');
  function featuresForKind() {
    const name = (category?.selectedOptions[0]?.textContent || '').toLowerCase();
    const wanted = category?.value ? kinds.find(([pattern]) => pattern.test(name))?.[1] : null;
    $$('.pf-kind', form).forEach(box => {
      const input = $('input', box), fits = !wanted || wanted.includes(box.dataset.field) || input.value;
      (fits ? features : other).append(box);
    });
  }
  category?.addEventListener('change', featuresForKind);

  /* ---- Colombian money ---- */
  const money = value => { const digits = value.split(',')[0].replace(/\D/g, '').replace(/^0+(?=\d)/, ''); return digits.replace(/\B(?=(\d{3})+(?!\d))/g, '.'); };
  $$('[data-money]', form).forEach(input => input.addEventListener('input', () => {
    const fromEnd = input.value.length - input.selectionStart;
    input.value = money(input.value);
    const at = Math.max(0, input.value.length - fromEnd); input.setSelectionRange(at, at);
  }));

  /* ---- Preview and what is missing ---- */
  function preview() {
    const cover = (state.photos || []).find(photo => photo.is_primary && photo.url) || (state.photos || [])[0];
    const box = $('[data-preview-photo]');
    if (cover?.url) { let img = $('img', box); if (!img) { img = make('img'); img.alt = ''; box.replaceChildren(img); } if (img.src !== new URL(cover.url, location.href).href) img.src = cover.url; }
    else box.replaceChildren(icon('diamond'));
    $('[data-preview-name]').textContent = form.elements.name_es?.value || 'Nombre de la joya';
    const price = form.elements.price_cents?.value, offer = form.elements.sale_price_cents?.value, line = $('[data-preview-price]');
    line.replaceChildren();
    if (offer && price) { line.append(make('s', '', `$ ${price}`), ` $ ${offer}`); } else line.textContent = price ? `$ ${price}` : form.elements.price_cents ? 'Sin precio' : '';
    $('[data-preview-text]').textContent = form.elements.short_description_es?.value || '';
  }
  const PLAIN = {'categoría': 'Elegir la categoría', 'precio': 'Escribir el precio', 'nombre en español': 'Escribir el nombre', 'dirección web en español': 'Escribir el enlace del producto', 'descripción corta en español': 'Escribir la descripción corta', 'al menos una foto lista': 'Subir al menos una fotografía', 'foto principal lista': 'Elegir la portada', 'la foto principal aún se está procesando': 'La portada se está preparando: espera unos segundos'};
  function missing() {
    const box = $('[data-missing]');
    if (!box) return;
    let rows = state.missing || [];
    if (rows.includes('al menos una foto lista')) rows = rows.filter(text => text !== 'foto principal lista');
    box.replaceChildren();
    if (!rows.length) { box.append(Object.assign(make('p', 'sp-note', 'Todo listo para publicar.'), {})); box.firstChild.dataset.tone = 'ok'; return; }
    box.append(make('h3', '', 'Para publicar falta'));
    const list = make('ul', 'pf-missing');
    rows.forEach(text => { const li = make('li'), button = make('button', 'sp-btn', PLAIN[text] || text); button.type = 'button'; button.addEventListener('click', () => go(stepOfMissing(text))); li.append(button); list.append(li); });
    box.append(list);
  }

  /* ---- Photographs ---- */
  const list = $('[data-photos]'), live = $('[data-photo-live]'), problem = $('[data-photo-error]');
  let uploads = 0, poll = 0;
  function update(data) {
    state = {...state, ...data};
    drawPhotos(); drawVideo(); missing(); preview(); markSteps();
    clearTimeout(poll);
    if (config.id && ((state.photos || []).some(photo => photo.status === 'pending') || state.video?.status === 'pending')) {
      poll = setTimeout(() => send(endpoint('status')).then(({photos, video, missing: rest}) => update({photos, video, missing: rest})).catch(() => { poll = setTimeout(() => update({}), 5000); }), 1800);
    }
  }
  let chain = Promise.resolve();
  function applyPhotos(rows, extra, message) {
    const known = state.photos.map(photo => photo.id);
    const primary = extra.primary ?? rows.find(photo => photo.is_primary)?.id ?? rows[0]?.id;
    let hover = 'hover' in extra ? extra.hover : rows.find(photo => photo.is_hover)?.id ?? null;
    if (hover === primary) hover = null;
    const body = {known, primary, hover, photos: rows.map(({id, alt_es, alt_en}) => ({id, alt_es, alt_en}))};
    problem.textContent = '';
    chain = chain.then(() => send(endpoint('photo_state'), JSON.stringify(body), {'Content-Type': 'application/json'}))
      .then(data => { update({photos: data.photos, missing: data.missing}); live.textContent = message; say(draft ? 'Fotografías guardadas' : 'Fotografías guardadas en la tienda', 'ok'); })
      .catch(error => { problem.textContent = error.message; if (error.data.photos) update({photos: error.data.photos}); else drawPhotos(); });
    return chain;
  }
  function ask(title, text, yes) {
    const dialog = $('#pf-ask'); $('#pf-ask-t').textContent = title; $('[data-ask-text]').textContent = text; $('[data-ask-yes]').textContent = yes; dialog.returnValue = 'no'; dialog.showModal();
    return new Promise(resolve => dialog.addEventListener('close', () => resolve(dialog.returnValue === 'yes'), {once: true}));
  }
  function photoButton(name, label, action, photo, text) {
    const button = make('button', text ? 'sp-btn' : 'sp-btn pf-square'); button.type = 'button'; button.append(icon(name)); button.dataset.act = name; button.dataset.photo = photo.id;
    if (text) button.append(text); else { button.setAttribute('aria-label', label); button.title = label; }
    button.addEventListener('click', action); return button;
  }
  let dragged = null;
  function drawPhotos() {
    const active = document.activeElement?.closest?.('[data-photos]') ? {act: document.activeElement.dataset.act, photo: document.activeElement.dataset.photo} : null;
    const rows = state.photos || [], busy = $$('li[data-upload]', list);
    list.replaceChildren(...rows.map((photo, index) => {
      const li = make('li'), number = index + 1; li.draggable = true; li.dataset.id = photo.id;
      const box = make('div', 'pf-photo');
      if (photo.url) { const img = make('img'); img.src = photo.url; img.alt = photo.alt_es || `Fotografía ${number}`; box.append(img); }
      if (photo.is_primary) box.append(make('span', 'sp-tag pf-badge', 'Portada')); else if (photo.is_hover) box.append(make('span', 'sp-tag pf-badge', 'Segunda foto'));
      if (photo.status === 'pending') box.append(make('span', 'pf-wait', 'Preparando…'));
      if (photo.status === 'failed') { const wait = make('span', 'pf-wait', 'No se pudo preparar. '); const retry = make('button', '', 'Reintentar'); retry.type = 'button'; retry.addEventListener('click', () => send(endpoint('photo_retry', photo.id), new FormData()).then(() => update({photos: rows.map(row => row.id === photo.id ? {...row, status: 'pending'} : row)})).catch(error => { problem.textContent = error.message; })); wait.append(retry); box.append(wait); }
      const tools = make('div', 'pf-tools');
      const move = step => { const copy = [...rows]; copy.splice(index, 1); copy.splice(index + step, 0, photo); state.photos = copy; drawPhotos(); applyPhotos(copy, {}, `Fotografía movida al lugar ${number + step}`); };
      const before = photoButton('arrow_back', `Mover antes la fotografía ${number}`, () => move(-1), photo), after = photoButton('arrow_forward', `Mover después la fotografía ${number}`, () => move(1), photo);
      before.disabled = index === 0; after.disabled = index === rows.length - 1;
      const more = make('details', 'pf-more'); more.dataset.popover = '';
      const summary = make('summary', 'sp-btn pf-square'); summary.append(icon('more_horiz')); summary.setAttribute('aria-label', `Más opciones de la fotografía ${number}`);
      const menu = make('div', 'sp-menu');
      const item = (name, text, action, danger) => { const button = make('button', danger ? 'sp-danger' : ''); button.type = 'button'; button.append(icon(name), text); button.addEventListener('click', () => { more.open = false; action(); }); menu.append(button); };
      if (!photo.is_primary) item('visibility', photo.is_hover ? 'Quitar como segunda foto' : 'Mostrar al pasar el cursor', () => applyPhotos(rows, {hover: photo.is_hover ? null : photo.id}, 'Segunda foto actualizada'));
      item('swap_horiz', 'Cambiar esta fotografía', () => replace(photo));
      item('description', 'Describir la fotografía', () => describe(photo));
      if (config.can_delete_photos) item('delete', 'Eliminar', async () => { if (await ask('¿Eliminar esta fotografía?', draft ? 'Se quita de la joya y no se puede recuperar.' : 'Se quita de la tienda enseguida y no se puede recuperar.', 'Eliminar')) applyPhotos(rows.filter(row => row.id !== photo.id), {}, 'Fotografía eliminada'); }, true);
      more.append(summary, menu);
      if (!photo.is_primary) tools.append(photoButton('star', '', () => applyPhotos(rows, {primary: photo.id}, `La fotografía ${number} es la portada`), photo, 'Portada'));
      tools.append(before, after, more); li.append(box, tools);
      li.addEventListener('dragstart', event => { dragged = photo.id; event.dataTransfer.effectAllowed = 'move'; });
      li.addEventListener('dragover', event => { if (dragged !== null && dragged !== photo.id) { event.preventDefault(); li.classList.add('pf-over'); } });
      li.addEventListener('dragleave', () => li.classList.remove('pf-over'));
      li.addEventListener('drop', event => { li.classList.remove('pf-over'); if (dragged === null || dragged === photo.id) return; event.preventDefault(); const from = rows.findIndex(row => row.id === dragged), copy = [...rows], [moved] = copy.splice(from, 1); copy.splice(index, 0, moved); state.photos = copy; drawPhotos(); applyPhotos(copy, {}, 'Orden actualizado'); });
      li.addEventListener('dragend', () => { dragged = null; });
      return li;
    }), ...busy);
    if (active?.photo) { const target = $(`[data-act="${active.act}"][data-photo="${active.photo}"]`, list); if (target && !target.disabled) target.focus(); else $(`[data-photo="${active.photo}"]:not(:disabled)`, list)?.focus(); }
  }
  function describe(photo) {
    const dialog = $('#pf-alt'), es = $('#pf-alt-es'), en = $('#pf-alt-en'); es.value = photo.alt_es; en.value = photo.alt_en; dialog.returnValue = 'no'; dialog.showModal();
    dialog.addEventListener('close', () => { if (dialog.returnValue === 'yes') applyPhotos(state.photos.map(row => row.id === photo.id ? {...row, alt_es: es.value, alt_en: en.value} : row), {}, 'Descripción guardada'); }, {once: true});
  }
  function transfer(url, body, progress) {
    return new Promise((resolve, reject) => {
      const xhr = new XMLHttpRequest(); xhr.open('POST', url); xhr.setRequestHeader('X-CSRFToken', csrf()); xhr.setRequestHeader('Accept', 'application/json');
      xhr.upload.addEventListener('progress', event => { if (event.lengthComputable) progress(event.loaded / event.total); });
      xhr.addEventListener('error', () => reject(new Failure('Se perdió la conexión.', 0)));
      xhr.addEventListener('load', () => read(new Response(xhr.response, {status: xhr.status || 500, headers: {'content-type': xhr.getResponseHeader('content-type') || ''}})).then(resolve, reject));
      xhr.send(body);
    });
  }
  function checkPhoto(file) {
    if (!/^image\//.test(file.type) && !/\.(heic|heif|jpe?g|png|webp|avif)$/i.test(file.name)) return `«${file.name}» no es una fotografía. Usa JPG, PNG, WebP o las del iPhone.`;
    if (file.size > MAX_PHOTO) return `«${file.name}» pesa ${Math.round(file.size / 1048576)} MB. El máximo es 25 MB: envíatela por WhatsApp o recórtala y vuelve a intentarlo.`;
    return '';
  }
  async function upload(file) {
    const li = make('li'); li.dataset.upload = '';
    const box = make('div', 'pf-photo'), img = make('img'), bar = make('progress'), text = make('p', 'sp-hint', 'Subiendo…'), local = URL.createObjectURL(file);
    img.src = local; img.alt = ''; img.addEventListener('error', () => img.remove()); bar.max = 1; bar.value = 0; bar.setAttribute('aria-label', `Subiendo ${file.name}`);
    box.append(img); li.append(box, bar, text); list.append(li);
    const attempt = async () => {
      uploads += 1; bar.hidden = false; text.textContent = 'Subiendo…';
      try {
        await ensurePiece();
        const body = new FormData(); body.append('photo', file);
        const data = await transfer(endpoint('photo_upload'), body, value => { bar.value = value; if (value === 1) text.textContent = 'Preparando…'; });
        URL.revokeObjectURL(local); li.remove(); update({photos: data.photos, missing: data.missing}); live.textContent = `${file.name} subida`; say('Fotografías guardadas', 'ok');
      } catch (error) {
        bar.hidden = true; text.textContent = `${error.message} `; text.classList.add('sp-error');
        const retry = make('button', 'sp-btn', 'Reintentar'), remove = make('button', 'sp-btn sp-btn-quiet', 'Quitar'); retry.type = remove.type = 'button';
        retry.addEventListener('click', () => { text.classList.remove('sp-error'); attempt(); }); remove.addEventListener('click', () => li.remove()); text.append(retry, remove);
      } finally { uploads -= 1; }
    };
    await attempt();
  }
  async function addFiles(files) {
    problem.textContent = '';
    const problems = [], good = [];
    for (const file of files) { const text = checkPhoto(file); if (text) problems.push(text); else good.push(file); }
    problem.textContent = problems.join(' ');
    for (const file of good) await upload(file); // one at a time: keeps the order and works on slow phones
  }
  const files = $('[data-files]'), drop = $('[data-drop]');
  files.addEventListener('change', () => { const chosen = [...files.files]; files.value = ''; addFiles(chosen); });
  ['dragenter', 'dragover'].forEach(name => drop.addEventListener(name, event => { if (event.dataTransfer.types.includes('Files')) { event.preventDefault(); drop.classList.add('pf-over'); } }));
  ['dragleave', 'drop'].forEach(name => drop.addEventListener(name, () => drop.classList.remove('pf-over')));
  drop.addEventListener('drop', event => { event.preventDefault(); addFiles([...event.dataTransfer.files]); });
  const picker = make('input'); picker.type = 'file'; picker.accept = files.accept; picker.hidden = true; picker.setAttribute('aria-hidden', 'true'); root.append(picker);
  function replace(photo) {
    picker.value = '';
    picker.onchange = async () => {
      const file = picker.files[0]; if (!file) return;
      problem.textContent = checkPhoto(file); if (problem.textContent) return;
      uploads += 1; say('Subiendo la fotografía nueva…');
      try { const body = new FormData(); body.append('photo', file); const data = await transfer(endpoint('photo_replace', photo.id), body, () => {}); update({photos: data.photos, missing: data.missing}); live.textContent = 'Fotografía cambiada'; say('Fotografía cambiada', 'ok'); }
      catch (error) { problem.textContent = error.message; say('No se cambió la fotografía', 'bad'); }
      finally { uploads -= 1; }
    };
    picker.click();
  }

  /* ---- Video ---- */
  const videoBox = $('[data-video]');
  function drawVideo() {
    if (videoBox.dataset.busy) return;
    videoBox.replaceChildren();
    const video = state.video, label = make('label', 'sp-btn pf-file'), input = make('input'); input.type = 'file'; input.accept = 'video/mp4,video/quicktime,video/webm,.mov';
    if (video) {
      if (video.poster) { const img = make('img'); img.src = video.poster; img.alt = 'Imagen del video'; videoBox.append(img); }
      videoBox.append(make('p', '', video.status === 'pending' ? 'Estamos preparando el video. Puedes seguir con lo demás.' : video.status === 'failed' ? 'No pudimos preparar este video. Prueba con otro.' : 'El video está listo.'));
    }
    label.append(input, icon('videocam'), video ? 'Cambiar el video' : 'Elegir un video'); videoBox.append(label);
    if (video && config.can_delete_video) { const remove = make('button', 'sp-btn sp-btn-danger', 'Quitar el video'); remove.type = 'button'; remove.addEventListener('click', async () => { if (!(await ask('¿Quitar el video?', 'No se puede recuperar.', 'Quitar'))) return; const body = new FormData(); body.append('action', 'delete'); send(endpoint('video'), body).then(data => update({video: data.video})).catch(videoError); }); videoBox.append(remove); }
    input.addEventListener('change', async () => {
      const file = input.files[0]; if (!file) return;
      if (file.size > MAX_VIDEO) { videoError({message: 'El video pesa más de 150 MB. Prueba con uno más corto.'}); return; }
      const bar = make('progress'); bar.max = 1; bar.value = 0; bar.setAttribute('aria-label', 'Subiendo el video'); videoBox.dataset.busy = '1'; videoBox.replaceChildren(make('p', '', 'Subiendo el video…'), bar); uploads += 1;
      let failed = null;
      try { await ensurePiece(); const body = new FormData(); body.append('video', file); const data = await transfer(endpoint('video'), body, value => { bar.value = value; }); state.video = data.video; }
      catch (error) { failed = error; }
      finally { uploads -= 1; delete videoBox.dataset.busy; update({}); if (failed) videoError(failed); }
    });
  }
  function videoError(error) { const text = make('p', 'sp-error', error.message); text.setAttribute('role', 'alert'); videoBox.append(text); }

  /* ---- Publish, sell and category windows ---- */
  $('[data-publish]')?.addEventListener('click', async event => {
    const button = event.currentTarget; if (button.disabled) return;
    if (uploads) { say('Espera a que terminen de subir las fotos'); return; }
    button.disabled = true;
    try {
      if (dirty || !config.id) { dirty = true; if (!(await save())) { confirmLeave(); return; } }
      if (state.missing?.length) { missing(); say('Todavía falta algo para publicar', 'bad'); $('[data-missing]').scrollIntoView({block: 'center'}); $('[data-missing] button')?.focus({preventScroll: true}); return; }
      say('Publicando…');
      await send(endpoint('publish'), new FormData());
      submitting = true; dirty = false; stopped = true; say('Publicada', 'ok');
      $('[data-done-store]').href = `/es/piezas/${encodeURIComponent(form.elements.slug_es?.value || state.slug_es)}`;
      const done = $('#pf-done'); done.showModal(); $('#pf-done-t').focus(); done.addEventListener('close', () => location.reload());
    } catch (error) {
      if (error.data.missing) update({missing: error.data.missing});
      say(error.message, 'bad');
    } finally { button.disabled = false; }
  });
  $$('[data-open]').forEach(button => button.addEventListener('click', () => document.getElementById(button.dataset.open).showModal()));
  $$('dialog [data-close]').forEach(button => button.addEventListener('click', () => button.closest('dialog').close()));
  $('[data-sell-form]')?.addEventListener('submit', async event => {
    event.preventDefault(); const button = event.submitter || $('[type=submit]', event.target); button.disabled = true;
    try { await send(endpoint('sell'), new FormData(event.target)); if (!dirty) submitting = true; location.reload(); }
    catch (error) { $('[data-sell-error]').textContent = error.message; button.disabled = false; }
  });
  $('[data-unsell]')?.addEventListener('click', async event => {
    const button = event.currentTarget;
    if (!(await ask('¿Deshacer la venta física?', 'La joya vuelve a estar como antes de marcarla vendida. La corrección queda en el historial.', 'Deshacer la venta'))) return;
    button.disabled = true;
    try { await send(endpoint('unsell'), new FormData()); if (!dirty) submitting = true; location.reload(); } catch (error) { say(error.message, 'bad'); button.disabled = false; }
  });
  const quick = $('[data-category-form]');
  quick?.addEventListener('submit', async event => {
    event.preventDefault(); const button = $('[type=submit]', quick); button.disabled = true;
    $$('[data-category-error]', quick).forEach(el => { el.textContent = ''; });
    try {
      const response = await fetch(quick.action, {method: 'POST', body: new FormData(quick), credentials: 'same-origin'});
      if (!response.ok) { const data = response.status === 400 ? await response.json() : {errors: {__all__: ['No se pudo crear. Revisa tus permisos o entra de nuevo.']}}; for (const [name, texts] of Object.entries(data.errors)) ($(`[data-category-error="${name}"]`, quick) || $('[data-category-error=__all__]', quick)).textContent = texts.join(' '); return; }
      const data = await response.json(), option = new Option(data.label, data.id, true, true); category.append(option);
      if (!quick.elements.parent.value) quick.elements.parent.append(new Option(data.label, data.id));
      category.value = String(data.id); category.dispatchEvent(new Event('change', {bubbles: true})); quick.reset(); $('#pf-category').close(); category.focus();
    } catch { $('[data-category-error=__all__]', quick).textContent = 'No hay conexión. Inténtalo de nuevo.'; }
    finally { button.disabled = false; }
  });
  $('[data-related-filter]')?.addEventListener('input', event => { const plain = text => text.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase(), term = plain(event.target.value); $$('.pf-related label', form).forEach(label => { label.hidden = !plain(label.textContent).includes(term); }); });

  featuresForKind(); update({});
  const wrong = $('[data-error]:not(:empty)', form);
  if (wrong) wrong.closest('details')?.setAttribute('open', '');
  go(wrong ? wrong.closest('[data-panel]').dataset.panel : location.hash.slice(1), false);
  if (!draft && wrong) { dirty = true; say('No se guardó: revisa lo que está en rojo', 'bad'); }
})();
