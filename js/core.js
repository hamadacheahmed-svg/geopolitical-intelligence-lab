/* Research OS — core: utilities, storage, statistics */
window.RO = window.RO || {};
(() => {
const U = RO.u = {};
U.esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
U.$ = (s, r = document) => r.querySelector(s);
U.$$ = (s, r = document) => [...r.querySelectorAll(s)];
U.today = () => { const d = new Date(); return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); };
U.addDays = (iso, n) => { const [y, m, d] = iso.split('-').map(Number); const t = new Date(y, m - 1, d + n); return t.getFullYear() + '-' + String(t.getMonth() + 1).padStart(2, '0') + '-' + String(t.getDate()).padStart(2, '0'); };
U.fmtD = s => { if (!s || !/^\d{4}-\d{2}-\d{2}/.test(s)) return s || ''; const [y, m, d] = s.slice(0, 10).split('-').map(Number); return new Date(y, m - 1, d).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' }); };
U.fmtDT = s => { if (!s) return ''; const d = new Date(s); return isNaN(d) ? s : d.toLocaleString('en-GB', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }); };
U.daysUntil = iso => { if (!iso) return null; const [y, m, d] = iso.split('-').map(Number); const t = new Date(y, m - 1, d), n = new Date(); n.setHours(0, 0, 0, 0); return Math.round((t - n) / 864e5); };
U.uid = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
U.debounce = (fn, ms) => { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; };
U.words = s => (String(s || '').trim().match(/\S+/g) || []).length;
U.clone = o => JSON.parse(JSON.stringify(o));
U.isURL = s => /^https?:\/\/\S+$/i.test(s);
U.safeURL = s => /^https:\/\//i.test(s || '') ? s : '';

/* ---------- CSV ---------- */
U.parseCSV = text => {
  text = String(text).replace(/^﻿/, '');
  const rows = []; let row = [], f = '', q = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (q) { if (c === '"') { if (text[i + 1] === '"') { f += '"'; i++; } else q = false; } else f += c; }
    else if (c === '"') q = true;
    else if (c === ',') { row.push(f); f = ''; }
    else if (c === '\n' || c === '\r') { if (c === '\r' && text[i + 1] === '\n') i++; row.push(f); rows.push(row); row = []; f = ''; }
    else f += c;
  }
  if (q) throw new Error('The file ends inside a quoted field. Check for an unmatched double quote.');
  if (f !== '' || row.length) { row.push(f); rows.push(row); }
  return rows.filter(r => !(r.length === 1 && r[0].trim() === ''));
};
U.toCSV = (header, rows) => {
  const q = v => { v = v == null ? '' : Array.isArray(v) ? v.join('; ') : String(v); return /[",\n\r]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; };
  return [header.map(q).join(',')].concat(rows.map(r => r.map(q).join(','))).join('\r\n');
};

/* ---------- statistics ---------- */
const S = RO.stats = {};
S.num = v => { if (v === '' || v == null) return NaN; const n = Number(String(v).replace(/,/g, '')); return n; };
S.mean = a => a.length ? a.reduce((x, y) => x + y, 0) / a.length : NaN;
S.sd = a => { if (a.length < 2) return NaN; const m = S.mean(a); return Math.sqrt(a.reduce((s, x) => s + (x - m) ** 2, 0) / (a.length - 1)); };
S.pearson = (x, y) => {
  const p = []; for (let i = 0; i < x.length; i++) if (isFinite(x[i]) && isFinite(y[i])) p.push([x[i], y[i]]);
  const n = p.length; if (n < 3) return { r: NaN, n };
  const mx = S.mean(p.map(a => a[0])), my = S.mean(p.map(a => a[1]));
  let sxy = 0, sxx = 0, syy = 0; for (const [a, b] of p) { sxy += (a - mx) * (b - my); sxx += (a - mx) ** 2; syy += (b - my) ** 2; }
  return { r: sxx && syy ? sxy / Math.sqrt(sxx * syy) : NaN, n, slope: sxx ? sxy / sxx : NaN, icpt: sxx ? my - (sxy / sxx) * mx : NaN };
};
/* Brier score (0–1 binary form) with Murphy (1973) decomposition over 10 bins */
S.brier = items => {
  const r = items.filter(i => isFinite(i.p) && (i.o === 0 || i.o === 1));
  const n = r.length; if (!n) return null;
  const bs = r.reduce((s, i) => s + (i.p - i.o) ** 2, 0) / n;
  const base = r.reduce((s, i) => s + i.o, 0) / n;
  const bins = Array.from({ length: 10 }, () => ({ n: 0, p: 0, o: 0 }));
  r.forEach(i => { const k = Math.min(9, Math.floor(i.p * 10)); bins[k].n++; bins[k].p += i.p; bins[k].o += i.o; });
  let rel = 0, res = 0;
  bins.forEach(b => { if (!b.n) return; const mp = b.p / b.n, ob = b.o / b.n; rel += b.n * (mp - ob) ** 2; res += b.n * (ob - base) ** 2; });
  return { n, bs, base, clim: base * (1 - base), rel: rel / n, res: res / n, unc: base * (1 - base),
    bins: bins.map(b => b.n ? { n: b.n, mp: b.p / b.n, ob: b.o / b.n } : null).filter(Boolean),
    skill: base > 0 && base < 1 ? 1 - bs / (base * (1 - base)) : NaN };
};
/* Seeded RNG for demonstration data */
S.rng = seed => () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };

/* ---------- storage ---------- */
const COLLS = ['projects', 'notes', 'timeline', 'priorities', 'countries', 'actors', 'events', 'relations', 'indicators', 'scenarios', 'sources', 'targets', 'models', 'datasets', 'documents', 'goals', 'risks', 'theoryapps', 'aisaves', 'meta'];
const LSKEY = 'research-os-v1';
const Store = RO.store = { mode: 'starting', db: null, data: {}, loaded: new Set(), subs: [], writeQ: Promise.resolve(), COLLS };
COLLS.forEach(c => Store.data[c] = {});
const emit = coll => Store.subs.forEach(f => { try { f(coll); } catch (e) { console.error(e); } });
Store.on = f => Store.subs.push(f);
Store.list = c => Object.values(Store.data[c] || {});
Store.get = (c, id) => (Store.data[c] || {})[id];
const lsRead = () => { try { return JSON.parse(localStorage.getItem(LSKEY)) || null; } catch { return null; } };
const lsWrite = () => {
  if (Store.mode !== 'local') return true;
  try { localStorage.setItem(LSKEY, JSON.stringify(Store.data)); return true; }
  catch (e) { RO.ui?.toast('This browser refused to save: its storage is full. Export a backup now.', 'err'); return false; }
};
const errMsg = e => {
  const c = e && e.code;
  if (c === 'quota_exceeded') return 'Storage is full: ' + (e.message || '') + ' Delete some records or large datasets.';
  if (c === 'invalid_argument') return 'The record could not be saved (it may be over 256 KB). ' + (e.message || '');
  if (c === 'resource_exhausted') return 'Too many saves at once. Wait a moment and try again.';
  if (c === 'revoked' || c === 'not_granted') return 'Saving is no longer available in this view. Export a backup to keep your work.';
  return (e && e.message) || String(e);
};
Store.errMsg = errMsg;
/* one write at a time, in order */
const queue = fn => (Store.writeQ = Store.writeQ.then(fn, fn));
const retry = async fn => { try { return await fn(); } catch (e) { if (e && e.code === 'unavailable') { await new Promise(r => setTimeout(r, 600 + Math.random() * 800)); return fn(); } throw e; } };

Store.put = (coll, rec, opts = {}) => {
  if (!COLLS.includes(coll) && coll !== 'dsrows') return Promise.reject(new Error('Unknown collection ' + coll));
  const r = U.clone(rec); const now = new Date().toISOString();
  if (!r.id) r.id = U.uid();
  const prev = Store.data[coll]?.[r.id];
  r.created = r.created || prev?.created || now; r.updated = now;
  if (coll !== 'dsrows') { Store.data[coll][r.id] = r; emit(coll); }
  return queue(async () => {
    if (Store.mode === 'db') await retry(() => Store.db.doc(coll + '/' + r.id).set(r));
    else if (coll !== 'dsrows' && !lsWrite()) throw new Error('Browser storage is full.');
    if (!opts.silent && coll !== 'meta' && coll !== 'dsrows') Store.log(prev ? 'Edited' : 'Created', coll, RO.schemas?.[coll]?.title?.(r) || r.title || r.name || '');
    return r;
  }).catch(e => { if (!prev) delete Store.data[coll][r.id]; else Store.data[coll][r.id] = prev; emit(coll); throw new Error(errMsg(e)); });
};
Store.del = (coll, id, opts = {}) => {
  const prev = Store.data[coll]?.[id]; if (Store.data[coll]) { delete Store.data[coll][id]; emit(coll); }
  return queue(async () => {
    if (Store.mode === 'db') await retry(() => Store.db.doc(coll + '/' + id).delete());
    else lsWrite();
    if (!opts.silent && prev && coll !== 'meta') Store.log('Deleted', coll, RO.schemas?.[coll]?.title?.(prev) || prev.title || prev.name || '');
  }).catch(e => { if (prev) { Store.data[coll][id] = prev; emit(coll); } throw new Error(errMsg(e)); });
};
/* activity log: one capped document */
Store.log = (what, coll, label) => {
  const a = U.clone(Store.data.meta.activity || { id: 'activity', items: [] });
  a.items = [{ t: new Date().toISOString(), what, coll, label: String(label).slice(0, 140) }].concat(a.items || []).slice(0, 60);
  a.updated = new Date().toISOString(); Store.data.meta.activity = a; emit('meta');
  if (Store.mode === 'db') return retry(() => Store.db.doc('meta/activity').set(a)).catch(() => {});
  lsWrite();
};

/* datasets: rows stored in chunks of about 150 KB */
Store.saveRows = async (dsId, rows) => {
  const chunks = []; let cur = [], size = 0;
  for (const r of rows) { const s = JSON.stringify(r).length + 1; if (size + s > 150000 && cur.length) { chunks.push(cur); cur = []; size = 0; } cur.push(r); size += s; }
  if (cur.length) chunks.push(cur);
  if (Store.mode === 'db') { for (let i = 0; i < chunks.length; i++) await queue(() => retry(() => Store.db.doc('dsrows/' + dsId + '~' + i).set({ ds: dsId, i, rows: chunks[i] }))); }
  else { try { localStorage.setItem(LSKEY + ':ds:' + dsId, JSON.stringify(rows)); } catch { throw new Error('This browser has no room for a dataset this large. It is shown for this visit only.'); } }
  return chunks.length;
};
Store.loadRows = async (ds) => {
  if (Store.rowsCache?.[ds.id]) return Store.rowsCache[ds.id];
  let rows = [];
  if (Store.mode === 'db') {
    const snap = await Store.db.collection('dsrows').where('ds', '==', ds.id).get();
    rows = snap.docs.map(d => d.data()).sort((a, b) => a.i - b.i).flatMap(d => d.rows);
  } else { try { rows = JSON.parse(localStorage.getItem(LSKEY + ':ds:' + ds.id)) || []; } catch { rows = []; } }
  (Store.rowsCache ||= {})[ds.id] = rows; return rows;
};
Store.delRows = async ds => {
  delete Store.rowsCache?.[ds.id];
  if (Store.mode === 'db') { for (let i = 0; i < (ds.chunks || 0); i++) await queue(() => retry(() => Store.db.doc('dsrows/' + ds.id + '~' + i).delete())); }
  else { try { localStorage.removeItem(LSKEY + ':ds:' + ds.id); } catch {} }
};

Store.init = async () => {
  const local = lsRead();
  let db = null;
  try { db = await Promise.race([window.claude?.use?.('db'), new Promise(r => setTimeout(() => r('timeout'), 15000))]); } catch { db = null; }
  if (db === 'timeout') db = null;
  if (!db) {
    Store.mode = 'local';
    if (local) COLLS.forEach(c => Store.data[c] = local[c] || {});
    COLLS.forEach(c => Store.loaded.add(c));
    emit('*'); return;
  }
  Store.db = db; Store.mode = 'db'; emit('*');
  let pending = COLLS.length;
  const timer = setTimeout(() => { if (pending > 0) RO.ui?.toast('Saved data is slow to arrive. What you see may be incomplete.', 'err'); }, 10000);
  COLLS.forEach(c => {
    let first = true;
    db.collection(c).onSnapshot(snap => {
      const next = {}; snap.docs.forEach(d => { next[d.id] = d.data(); });
      Store.data[c] = next;
      if (!snap.metadata.fromCache && first) { first = false; Store.loaded.add(c); if (--pending === 0) clearTimeout(timer); }
      emit(c);
    }, e => { Store.loaded.add(c); RO.ui?.toast('Could not load ' + c + ': ' + errMsg(e), 'err'); });
  });
};

/* backup */
Store.backup = async (withRows = true) => {
  const out = { app: 'Research OS', version: 1, exported: new Date().toISOString(), collections: {} };
  COLLS.forEach(c => out.collections[c] = Store.list(c));
  if (withRows) { out.datasetRows = {}; for (const ds of Store.list('datasets')) { try { out.datasetRows[ds.id] = await Store.loadRows(ds); } catch {} } }
  return out;
};
Store.restore = async (obj, mode, progress) => {
  if (!obj || typeof obj !== 'object' || !obj.collections) throw new Error('This is not a Research OS backup: it has no "collections" section.');
  const bad = Object.keys(obj.collections).filter(c => !COLLS.includes(c));
  if (bad.length) throw new Error('Unknown sections in backup: ' + bad.join(', '));
  if (mode === 'replace') {
    for (const c of COLLS) for (const r of Store.list(c)) { if (c === 'datasets') await Store.delRows(r); await Store.del(c, r.id, { silent: true }); }
  }
  let n = 0; const total = Object.values(obj.collections).reduce((s, a) => s + (Array.isArray(a) ? a.length : 0), 0);
  for (const [c, arr] of Object.entries(obj.collections)) {
    if (!Array.isArray(arr)) throw new Error('Section "' + c + '" is not a list.');
    for (const r of arr) {
      if (!r || typeof r !== 'object' || !r.id) continue;
      await Store.put(c, r, { silent: true }); n++; progress?.(n, total);
      if (c === 'datasets' && obj.datasetRows?.[r.id]) { const k = await Store.saveRows(r.id, obj.datasetRows[r.id]); if (k !== r.chunks) await Store.put('datasets', { ...r, chunks: k }, { silent: true }); }
    }
  }
  Store.log('Restored', 'meta', n + ' records from backup');
  return n;
};
})();
