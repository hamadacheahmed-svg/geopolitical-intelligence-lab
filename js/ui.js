/* Research OS — reusable UI components: toasts, dialog, record form, entity table, file IO, charts */
(() => {
const { esc, $, $$ } = RO.u;
const UI = RO.ui = {};

UI.toast = (msg, kind = '') => {
  const box = $('#toasts'); if (!box) return;
  const d = document.createElement('div'); d.className = 'toast ' + kind; d.setAttribute('role', kind === 'err' ? 'alert' : 'status'); d.textContent = msg;
  box.appendChild(d); setTimeout(() => d.remove(), kind === 'err' ? 8000 : 3500);
};

/* two-step delete button: first press arms it, second confirms */
UI.armed = (btn, onConfirm, label = 'Delete') => {
  btn.addEventListener('click', async e => {
    e.preventDefault();
    if (btn.dataset.armed) { delete btn.dataset.armed; btn.classList.remove('armed'); btn.textContent = label; await onConfirm(); return; }
    btn.dataset.armed = 1; btn.classList.add('armed'); btn.textContent = 'Press again to confirm';
    setTimeout(() => { if (btn.dataset.armed) { delete btn.dataset.armed; btn.classList.remove('armed'); btn.textContent = label; } }, 4000);
  });
};

/* ---------- dialog ---------- */
UI.dialog = ({ title, body, foot, wide, onClose }) => {
  const d = document.createElement('dialog');
  if (wide) d.style.width = 'min(1000px,96vw)';
  d.innerHTML = `<div class="dh"><h3>${esc(title)}</h3><button class="icon" data-x aria-label="Close">✕</button></div><div class="db"></div>${foot !== false ? '<div class="df"></div>' : ''}`;
  const b = $('.db', d); if (typeof body === 'string') b.innerHTML = body; else if (body) b.appendChild(body);
  document.body.appendChild(d);
  $('[data-x]', d).onclick = () => d.close();
  d.addEventListener('close', () => { onClose?.(); d.remove(); });
  d.showModal(); return d;
};

/* ---------- field rendering and validation ---------- */
const refOpts = (coll, val) => {
  const S = RO.schemas[coll]; const items = RO.store.list(coll).sort((a, b) => S.title(a).localeCompare(S.title(b)));
  return '<option value="">None</option>' + items.map(r => `<option value="${esc(r.id)}"${r.id === val ? ' selected' : ''}>${esc(S.title(r))}</option>`).join('');
};
UI.fieldHTML = (f, v) => {
  const id = 'f_' + f.k, req = f.req ? ' required' : '';
  const lab = `${esc(f.label)}${f.req ? ' *' : ''}${f.hint ? ` <span class="hint">${esc(f.hint)}</span>` : ''}`;
  let inp;
  v = v ?? (f.def !== undefined ? (typeof f.def === 'function' ? f.def() : f.def) : '');
  switch (f.t) {
    case 'textarea': inp = `<textarea id="${id}" name="${f.k}"${req} rows="${f.rows || 4}">${esc(v)}</textarea>`; break;
    case 'select': inp = `<select id="${id}" name="${f.k}"${req}>${f.req ? '' : '<option value="">—</option>'}${f.opts.map(o => `<option${o === v ? ' selected' : ''}>${esc(o)}</option>`).join('')}</select>`; break;
    case 'ref': inp = `<select id="${id}" name="${f.k}">${refOpts(f.ref, v)}</select>`; break;
    case 'party': inp = `<select id="${id}" name="${f.k}"${req}><option value="">Choose…</option>${['countries', 'actors'].map(c => `<optgroup label="${esc(RO.schemas[c].many)}">${RO.store.list(c).sort((x, y) => RO.schemas[c].title(x).localeCompare(RO.schemas[c].title(y))).map(r => `<option value="${c}:${esc(r.id)}"${c + ':' + r.id === v ? ' selected' : ''}>${esc(RO.schemas[c].title(r))}</option>`).join('')}</optgroup>`).join('')}</select>`; break;
    case 'tags': inp = `<input id="${id}" name="${f.k}" value="${esc(Array.isArray(v) ? v.join(', ') : v)}" placeholder="comma, separated"${f.list ? ` list="dl-${f.list}"` : ''}>`; break;
    case 'bool': inp = `<input type="checkbox" id="${id}" name="${f.k}"${v ? ' checked' : ''}>`; break;
    case 'pct': inp = `<input type="number" inputmode="decimal" min="0" max="100" step="any" id="${id}" name="${f.k}" value="${esc(v)}"${req}>`; break;
    case 'number': inp = `<input type="number" step="any" id="${id}" name="${f.k}" value="${esc(v)}"${f.min != null ? ` min="${f.min}"` : ''}${f.max != null ? ` max="${f.max}"` : ''}${req}>`; break;
    case 'date': inp = `<input type="date" id="${id}" name="${f.k}" value="${esc(v)}"${req}>`; break;
    default: inp = `<input id="${id}" name="${f.k}" value="${esc(v)}"${f.ph ? ` placeholder="${esc(f.ph)}"` : ''}${f.list ? ` list="dl-${f.list}"` : ''}${req}>`;
  }
  return `<label class="f${f.full || f.t === 'textarea' ? ' full' : ''}" data-k="${f.k}" for="${id}">${lab}${inp}<span class="ferr"></span></label>`;
};
UI.readField = (f, root) => {
  const el = $('#f_' + f.k, root); if (!el) return undefined;
  if (f.t === 'bool') return el.checked;
  if (f.t === 'tags') return el.value.split(/[,;]/).map(s => s.trim()).filter(Boolean);
  if (f.t === 'number' || f.t === 'pct') return el.value === '' ? '' : Number(el.value);
  return el.value.trim();
};
UI.validate = (schema, rec) => {
  const errs = {};
  for (const f of schema.fields) {
    const v = rec[f.k];
    const empty = v === '' || v == null || (Array.isArray(v) && !v.length);
    if (f.req && empty) { errs[f.k] = 'Required.'; continue; }
    if (empty) continue;
    if ((f.t === 'number' || f.t === 'pct') && !isFinite(v)) errs[f.k] = 'Enter a number.';
    else if (f.t === 'pct' && (v < 0 || v > 100)) errs[f.k] = 'Use a value from 0 to 100.';
    else if (f.t === 'number' && ((f.min != null && v < f.min) || (f.max != null && v > f.max))) errs[f.k] = `Use a value from ${f.min ?? '…'} to ${f.max ?? '…'}.`;
    else if (f.t === 'date' && !/^\d{4}-\d{2}-\d{2}$/.test(v)) errs[f.k] = 'Use the format YYYY-MM-DD.';
    else if (f.t === 'select' && !f.opts.includes(v)) errs[f.k] = 'Choose one of: ' + f.opts.join(', ') + '.';
    else if (f.t === 'url' && !RO.u.isURL(v)) errs[f.k] = 'Start the address with http:// or https://';
    else if (f.v) { const m = f.v(v, rec); if (m) errs[f.k] = m; }
  }
  if (schema.check) Object.assign(errs, schema.check(rec) || {});
  return errs;
};

/* record editor dialog */
UI.editRecord = (coll, rec, opts = {}) => {
  const S = RO.schemas[coll]; const isNew = !rec?.id; rec = rec ? RO.u.clone(rec) : { ...(opts.preset || {}) };
  const form = document.createElement('form'); form.noValidate = true; form.className = 'fgrid';
  form.innerHTML = (rec.demo ? '<p class="full notice">This is an illustrative example record, not real data.</p>' : '') + (S.help ? `<p class="full notice info">${S.help}</p>` : '') + S.fields.map(f => UI.fieldHTML(f, rec[f.k])).join('') + (S.extra ? `<div class="full">${S.extra(rec)}</div>` : '');
  const d = UI.dialog({ title: (isNew ? 'New ' : 'Edit ') + S.one, body: form });
  const foot = $('.df', d);
  foot.innerHTML = `<div class="btns">${isNew ? '' : '<button type="button" class="danger" data-del>Delete</button>'}</div><div class="btns"><button type="button" data-cancel>Cancel</button><button type="button" class="pri" data-save>Save</button></div>`;
  $('[data-cancel]', foot).onclick = () => d.close();
  if (!isNew) UI.armed($('[data-del]', foot), async () => { try { await S.onDelete?.(rec); await RO.store.del(coll, rec.id); UI.toast(S.one + ' deleted.', 'ok'); d.close(); opts.onDone?.(); } catch (e) { UI.toast(e.message, 'err'); } });
  const save = async () => {
    const next = { ...rec }; S.fields.forEach(f => next[f.k] = UI.readField(f, form));
    const errs = UI.validate(S, next);
    $$('label.f', form).forEach(l => { const m = errs[l.dataset.k]; l.classList.toggle('err', !!m); $('.ferr', l).textContent = m || ''; });
    if (Object.keys(errs).length) { UI.toast('Please fix the highlighted fields.', 'err'); $('label.f.err input,label.f.err select,label.f.err textarea', form)?.focus(); return; }
    S.before?.(next, rec);
    $('[data-save]', foot).disabled = true;
    try { const saved = await RO.store.put(coll, next); UI.toast(S.one + ' saved.', 'ok'); d.close(); opts.onDone?.(saved); }
    catch (e) { UI.toast(e.message, 'err'); $('[data-save]', foot).disabled = false; }
  };
  $('[data-save]', foot).onclick = save;
  form.addEventListener('submit', e => { e.preventDefault(); save(); });
  S.wire?.(form, rec);
  setTimeout(() => $('input,textarea,select', form)?.focus(), 30);
  return d;
};

/* ---------- file IO ---------- */
UI.downloads = null;
UI.saveFile = async (filename, text, mime = 'text/plain') => {
  if (UI.downloads) {
    try { await UI.downloads.save({ filename, data: new Blob([text], { type: mime }) }); UI.toast('Saved ' + filename + '.', 'ok'); return; }
    catch (e) { if (e && /declin|cancel|abort/i.test(e.code + ' ' + e.message)) { UI.toast('Download cancelled.'); return; } }
  }
  UI.showText(filename, text);
};
UI.showText = (title, text) => {
  const body = document.createElement('div');
  body.innerHTML = `<p class="small mut">Downloads are not available in this view, so here is the content. Copy it and save it as <b>${esc(title)}</b>.</p><textarea style="min-height:320px;font-family:'IBM Plex Mono',monospace;font-size:13px" readonly></textarea>`;
  $('textarea', body).value = text;
  const d = UI.dialog({ title, body });
  $('.df', d).innerHTML = '<span></span><button class="pri" type="button">Copy</button>';
  $('.df button', d).onclick = () => UI.copy(text);
};
UI.copy = async text => { try { await navigator.clipboard.writeText(text); UI.toast('Copied to clipboard.', 'ok'); } catch { UI.toast('The browser blocked copying. Select the text and copy it manually.', 'err'); } };
UI.pickFile = accept => new Promise(res => {
  const i = document.createElement('input'); i.type = 'file'; i.accept = accept; i.style.display = 'none'; document.body.appendChild(i);
  i.onchange = () => { const f = i.files[0]; i.remove(); res(f || null); }; i.click();
});
UI.readFile = f => new Promise((res, rej) => { const r = new FileReader(); r.onload = () => res(r.result); r.onerror = () => rej(new Error('Could not read the file.')); r.readAsText(f); });

/* ---------- entity table ---------- */
/* opts: {coll, preset (fixed filter + defaults), cols, title} */
UI.entityView = (root, opts) => {
  const S = RO.schemas[opts.coll], coll = opts.coll;
  const st = UI._state[opts.key || coll] ||= { q: '', sort: S.sort || null, dir: S.sortDir || 1, f: {} };
  const cols = opts.cols || S.cols;
  const filters = (S.filters || []).filter(k => !(opts.preset && k in opts.preset));
  root.innerHTML = `<div class="toolbar">
    <label class="f grow"><span class="sr">Search</span><input type="search" data-q placeholder="Search ${esc(S.many.toLowerCase())}" value="${esc(st.q)}"></label>
    ${filters.map(k => { const f = S.fields.find(x => x.k === k); const o = f.t === 'ref' ? RO.store.list(f.ref).map(r => [r.id, RO.schemas[f.ref].title(r)]).sort((x, y) => x[1].localeCompare(y[1])) : f.opts ? f.opts.map(x => [x, x]) : [...new Set(RO.store.list(coll).map(r => r[k]).filter(Boolean))].sort().map(x => [x, x]); return `<label class="f"><span class="sr">${esc(f.label)}</span><select data-f="${k}"><option value="">${esc(f.label)}: all</option>${o.map(([v, l]) => `<option value="${esc(v)}"${st.f[k] === v ? ' selected' : ''}>${esc(l)}</option>`).join('')}</select></label>`; }).join('')}
    <button class="pri" data-new>New ${esc(S.one.toLowerCase())}</button>
    <button data-io>Import / export</button>
  </div><div data-body></div>`;
  const body = $('[data-body]', root);
  const rows = () => {
    let L = RO.store.list(coll);
    if (opts.preset) L = L.filter(r => Object.entries(opts.preset).every(([k, v]) => r[k] === v));
    for (const [k, v] of Object.entries(st.f)) if (v) L = L.filter(r => r[k] === v);
    if (st.q) { const q = st.q.toLowerCase(); L = L.filter(r => S.fields.some(f => { let v = r[f.k]; if (f.t === 'ref') v = RO.store.get(f.ref, v) ? RO.schemas[f.ref].title(RO.store.get(f.ref, v)) : ''; if (f.t === 'party') v = RO.partyName(v); return String(Array.isArray(v) ? v.join(' ') : v ?? '').toLowerCase().includes(q); })); }
    if (st.sort) { const c = cols.find(c => c.k === st.sort); const key = c?.sort || (r => r[st.sort] ?? ''); L.sort((a, b) => { const x = key(a), y = key(b); return (typeof x === 'number' && typeof y === 'number' ? x - y : String(x).localeCompare(String(y), 'en', { numeric: true })) * st.dir; }); }
    return L;
  };
  const draw = () => {
    const L = rows(), total = RO.store.list(coll).filter(r => !opts.preset || Object.entries(opts.preset).every(([k, v]) => r[k] === v)).length;
    if (!total) { body.innerHTML = `<div class="empty">${S.empty || 'Nothing here yet.'} <button class="link" data-new2>Add the first ${esc(S.one.toLowerCase())}</button></div>`; $('[data-new2]', body).onclick = () => UI.editRecord(coll, null, { preset: opts.preset }); return; }
    body.innerHTML = `<p class="tiny dim" style="margin:0 0 6px">${L.length} of ${total} shown. Select a row to edit.</p><div class="tablewrap"><table class="stack"><thead><tr>${cols.map(c => `<th class="${c.num ? 'num' : ''}"><button data-s="${c.k}" aria-label="Sort by ${esc(c.label)}">${esc(c.label)}${st.sort === c.k ? (st.dir > 0 ? ' ▲' : ' ▼') : ''}</button></th>`).join('')}</tr></thead><tbody>${L.map(r => `<tr data-id="${esc(r.id)}" tabindex="0">${cols.map(c => `<td data-l="${esc(c.label)}" class="${c.num ? 'num' : ''}">${c.html ? c.html(r) : esc(Array.isArray(r[c.k]) ? r[c.k].join(', ') : c.fmt ? c.fmt(r[c.k], r) : r[c.k])}${c === cols[0] && r.demo ? ' <span class="tag b-demo">Illustrative</span>' : ''}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
    if (!L.length) body.insertAdjacentHTML('beforeend', '<p class="mut small" style="margin-top:8px">No records match the search or filters.</p>');
  };
  $('[data-q]', root).addEventListener('input', e => { st.q = e.target.value; draw(); });
  $$('[data-f]', root).forEach(s => s.addEventListener('change', e => { st.f[s.dataset.f] = e.target.value; draw(); }));
  $('[data-new]', root).onclick = () => UI.editRecord(coll, null, { preset: opts.preset });
  $('[data-io]', root).onclick = () => UI.ioDialog(coll, opts.preset);
  body.addEventListener('click', e => {
    const s = e.target.closest('[data-s]'); if (s) { st.dir = st.sort === s.dataset.s ? -st.dir : 1; st.sort = s.dataset.s; draw(); return; }
    if (e.target.closest('a,button')) return;
    const tr = e.target.closest('tr[data-id]'); if (tr) (opts.open || (r => UI.editRecord(coll, r)))(RO.store.get(coll, tr.dataset.id));
  });
  body.addEventListener('keydown', e => { if (e.key === 'Enter') { const tr = e.target.closest('tr[data-id]'); if (tr) (opts.open || (r => UI.editRecord(coll, r)))(RO.store.get(coll, tr.dataset.id)); } });
  draw(); return { draw };
};
UI._state = {};

/* CSV / JSON import-export for one collection */
UI.ioDialog = (coll, preset) => {
  const S = RO.schemas[coll];
  const body = document.createElement('div');
  body.innerHTML = `<h4>Export</h4><p class="small mut">Exports every ${esc(S.one.toLowerCase())} record${preset ? ' in this view' : ''}. CSV opens in Excel or pandas; JSON keeps everything exactly.</p>
  <div class="btns" style="margin-bottom:18px"><button data-ecsv>Export CSV</button><button data-ejson>Export JSON</button><button data-tmpl>CSV template</button></div>
  <h4>Import</h4><p class="small mut">CSV headers must match field names or labels (use the template). Each row is checked; rows with errors are skipped and listed. Rows with an <code>id</code> that already exists update that record.</p>
  <div class="btns"><button data-icsv>Import CSV</button><button data-ijson>Import JSON</button></div><div data-rep class="small" style="margin-top:12px"></div>`;
  const d = UI.dialog({ title: S.many + ': import and export', body, foot: false });
  const recs = () => RO.store.list(coll).filter(r => !preset || Object.entries(preset).every(([k, v]) => r[k] === v));
  const hdr = ['id', ...S.fields.map(f => f.k)];
  const rowOf = r => [r.id, ...S.fields.map(f => f.t === 'ref' ? r[f.k] : r[f.k])];
  $('[data-ecsv]', body).onclick = () => UI.saveFile(coll + '-' + RO.u.today() + '.csv', RO.u.toCSV(hdr, recs().map(rowOf)), 'text/csv');
  $('[data-ejson]', body).onclick = () => UI.saveFile(coll + '-' + RO.u.today() + '.json', JSON.stringify(recs(), null, 2), 'application/json');
  $('[data-tmpl]', body).onclick = () => UI.saveFile(coll + '-template.csv', RO.u.toCSV(hdr, []), 'text/csv');
  const rep = $('[data-rep]', body);
  const ingest = async list => {
    let ok = 0; const bad = [];
    for (let i = 0; i < list.length; i++) {
      const raw = list[i]; const rec = { ...(preset || {}) };
      if (raw.id) { const ex = RO.store.get(coll, String(raw.id)); Object.assign(rec, ex || {}, { id: String(raw.id) }); }
      for (const f of S.fields) {
        let v = raw[f.k] ?? raw[f.label]; if (v === undefined) continue;
        if (f.t === 'tags') v = Array.isArray(v) ? v : String(v).split(/[,;]/).map(s => s.trim()).filter(Boolean);
        else if (f.t === 'number' || f.t === 'pct') v = v === '' ? '' : Number(v);
        else if (f.t === 'bool') v = v === true || /^(true|yes|1)$/i.test(String(v));
        else v = String(v).trim();
        rec[f.k] = v;
      }
      const errs = UI.validate(S, rec);
      if (Object.keys(errs).length) { bad.push(`Row ${i + (raw.__csv ? 2 : 1)}: ` + Object.entries(errs).map(([k, m]) => `${S.fields.find(f => f.k === k)?.label || k}: ${m}`).join('; ')); continue; }
      try { await RO.store.put(coll, rec, { silent: true }); ok++; } catch (e) { bad.push(`Row ${i + 1}: ${e.message}`); }
      rep.textContent = `Importing… ${ok} saved`;
    }
    RO.store.log('Imported', coll, ok + ' ' + S.many.toLowerCase());
    rep.innerHTML = `<p><b>${ok}</b> imported, <b>${bad.length}</b> skipped.</p>` + (bad.length ? '<ul>' + bad.slice(0, 50).map(b => `<li>${esc(b)}</li>`).join('') + '</ul>' : '');
  };
  $('[data-icsv]', body).onclick = async () => {
    const f = await UI.pickFile('.csv,text/csv'); if (!f) return;
    try { const rows = RO.u.parseCSV(await UI.readFile(f)); if (rows.length < 2) throw new Error('The CSV has no data rows.'); const h = rows[0].map(s => s.trim()); await ingest(rows.slice(1).map(r => Object.fromEntries(h.map((k, i) => [k, r[i] ?? '']).concat([['__csv', 1]])))); }
    catch (e) { rep.innerHTML = `<p class="ferr">${esc(e.message)}</p>`; }
  };
  $('[data-ijson]', body).onclick = async () => {
    const f = await UI.pickFile('.json,application/json'); if (!f) return;
    try { const j = JSON.parse(await UI.readFile(f)); if (!Array.isArray(j)) throw new Error('Expected a JSON list of records.'); await ingest(j); }
    catch (e) { rep.innerHTML = `<p class="ferr">${esc(e.message.startsWith('Unexpected') ? 'This is not valid JSON: ' + e.message : e.message)}</p>`; }
  };
  return d;
};

/* ---------- charts (SVG drawn at container width) ---------- */
const CH = RO.chart = {};
const observers = new WeakMap();
CH.mount = (svg, draw) => { const ro = new ResizeObserver(() => draw(svg.clientWidth || 600)); ro.observe(svg); observers.set(svg, ro); draw(svg.clientWidth || 600); };
const ticks = (lo, hi, n = 5) => { if (!(hi > lo)) return [lo]; const step = Math.pow(10, Math.floor(Math.log10((hi - lo) / n))); const s = [1, 2, 5, 10].map(m => m * step).find(m => (hi - lo) / m <= n) || step * 10; const out = []; for (let v = Math.ceil(lo / s) * s; v <= hi + 1e-9; v += s) out.push(+v.toFixed(10)); return out; };
const fmtN = v => Math.abs(v) >= 1e4 ? (v / 1e3).toFixed(0) + 'k' : Math.abs(v) < 1 && v !== 0 ? v.toFixed(2) : String(+v.toFixed(2));
CH.axes = ({ W, H, pad, xd, yd, xl, yl, xpct, ypct }) => {
  const x = v => pad.l + (v - xd[0]) / (xd[1] - xd[0] || 1) * (W - pad.l - pad.r), y = v => H - pad.b - (v - yd[0]) / (yd[1] - yd[0] || 1) * (H - pad.t - pad.b);
  let g = '';
  ticks(yd[0], yd[1]).forEach(t => g += `<line x1="${pad.l}" x2="${W - pad.r}" y1="${y(t)}" y2="${y(t)}" stroke="var(--line)"/><text x="${pad.l - 6}" y="${y(t) + 4}" text-anchor="end">${ypct ? Math.round(t * 100) + '%' : fmtN(t)}</text>`);
  ticks(xd[0], xd[1], Math.max(2, Math.floor((W - pad.l - pad.r) / 80))).forEach(t => g += `<text x="${x(t)}" y="${H - pad.b + 16}" text-anchor="middle">${xpct ? Math.round(t * 100) + '%' : fmtN(t)}</text>`);
  if (xl) g += `<text x="${(pad.l + W - pad.r) / 2}" y="${H - 4}" text-anchor="middle">${esc(xl)}</text>`;
  if (yl) g += `<text x="12" y="${(pad.t + H - pad.b) / 2}" text-anchor="middle" transform="rotate(-90 12 ${(pad.t + H - pad.b) / 2})">${esc(yl)}</text>`;
  return { x, y, g };
};
CH.calibration = (svg, bins) => CH.mount(svg, W => {
  const H = 300, pad = { l: 50, r: 14, t: 12, b: 44 };
  const { x, y, g } = CH.axes({ W, H, pad, xd: [0, 1], yd: [0, 1], xl: 'Forecast probability', yl: 'Observed frequency', xpct: 1, ypct: 1 });
  let s = g + `<line x1="${x(0)}" y1="${y(0)}" x2="${x(1)}" y2="${y(1)}" stroke="var(--mut)" stroke-dasharray="4 4"/><text x="${x(.7)}" y="${y(.7) - 8}" transform="rotate(${-Math.atan2(H - pad.t - pad.b, W - pad.l - pad.r) * 180 / Math.PI} ${x(.7)} ${y(.7) - 8})">perfect calibration</text>`;
  if (bins.length > 1) s += `<polyline fill="none" stroke="var(--acc)" stroke-width="2" points="${bins.map(b => x(b.mp) + ',' + y(b.ob)).join(' ')}"/>`;
  bins.forEach(b => s += `<circle cx="${x(b.mp)}" cy="${y(b.ob)}" r="${4 + Math.sqrt(b.n) * 2.5}" fill="var(--acc)" fill-opacity=".85" stroke="var(--bg)" stroke-width="2"><title>${b.n} forecasts: mean ${Math.round(b.mp * 100)}%, happened ${Math.round(b.ob * 100)}%</title></circle>`);
  if (!bins.length) s += `<text x="${W / 2}" y="${H / 2}" text-anchor="middle">No resolved forecasts yet</text>`;
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`); svg.setAttribute('height', H); svg.innerHTML = s;
});
CH.scatter = (svg, pts, { xl, yl, fit }) => CH.mount(svg, W => {
  const H = 320, pad = { l: 56, r: 14, t: 12, b: 44 };
  const xs = pts.map(p => p[0]), ys = pts.map(p => p[1]);
  const pr = (a) => { let lo = Math.min(...a), hi = Math.max(...a); if (lo === hi) { lo -= 1; hi += 1; } const m = (hi - lo) * .05; return [lo - m, hi + m]; };
  const xd = pr(xs), yd = pr(ys);
  const { x, y, g } = CH.axes({ W, H, pad, xd, yd, xl, yl });
  let s = g + pts.slice(0, 5000).map(p => `<circle cx="${x(p[0]).toFixed(1)}" cy="${y(p[1]).toFixed(1)}" r="3.5" fill="var(--acc)" fill-opacity=".6"/>`).join('');
  if (fit && isFinite(fit.slope)) s += `<line x1="${x(xd[0])}" y1="${y(fit.icpt + fit.slope * xd[0])}" x2="${x(xd[1])}" y2="${y(fit.icpt + fit.slope * xd[1])}" stroke="var(--warn)" stroke-width="2"/>`;
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`); svg.setAttribute('height', H); svg.innerHTML = s;
});
CH.line = (svg, series, { xl, yl }) => CH.mount(svg, W => {
  const H = 320, pad = { l: 56, r: 14, t: 12, b: 44 };
  const all = series.flatMap(s => s.pts); if (!all.length) { svg.innerHTML = ''; return; }
  let xd = [Math.min(...all.map(p => p[0])), Math.max(...all.map(p => p[0]))], yd = [Math.min(...all.map(p => p[1])), Math.max(...all.map(p => p[1]))];
  if (yd[0] === yd[1]) yd = [yd[0] - 1, yd[1] + 1]; if (xd[0] === xd[1]) xd = [xd[0] - 1, xd[1] + 1];
  const { x, y, g } = CH.axes({ W, H, pad, xd, yd, xl, yl });
  const pal = ['#5aa9ff', '#f0b34a', '#4fc3a1', '#ff6b7a', '#b59cff', '#7dd3fc', '#fca5a5', '#d9f99d'];
  let s = g;
  series.slice(0, 8).forEach((se, i) => { const p = se.pts.slice().sort((a, b) => a[0] - b[0]); s += `<polyline fill="none" stroke="${pal[i]}" stroke-width="2" points="${p.map(q => x(q[0]).toFixed(1) + ',' + y(q[1]).toFixed(1)).join(' ')}"/>`; const last = p[p.length - 1]; s += `<text x="${Math.min(W - pad.r - 4, x(last[0]) + 4)}" y="${y(last[1]) - 6}" text-anchor="end" style="fill:${pal[i]}">${esc(se.name)}</text>`; });
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`); svg.setAttribute('height', H); svg.innerHTML = s;
});
CH.bars = (rows, max, fmt = v => v) => rows.map(r => `<div class="barrow"><span title="${esc(r.label)}" style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${esc(r.label)}</span><div class="prog"><i style="width:${Math.max(0, Math.min(100, r.v / (max || 1) * 100))}%;${r.color ? 'background:' + r.color : ''}"></i></div><b class="num">${esc(fmt(r.v))}</b></div>`).join('');
})();
