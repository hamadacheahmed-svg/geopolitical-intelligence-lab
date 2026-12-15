/* Research OS — app shell: navigation, routing, live re-rendering, boot */
(() => {
const { $, $$, esc } = RO.u, M = RO.modules;
const ic = d => `<svg viewBox="0 0 24 24" aria-hidden="true">${d}</svg>`;
const NAV = [
  ['dashboard', 'Dashboard', ic('<rect x="3" y="3" width="7" height="9"/><rect x="14" y="3" width="7" height="5"/><rect x="14" y="12" width="7" height="9"/><rect x="3" y="16" width="7" height="5"/>'), M.dashboard],
  ['centre', 'Intelligence centre', ic('<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/>'), M.centre],
  ['map', 'World map', ic('<path d="M9 4 3 6v14l6-2 6 2 6-2V4l-6 2z"/><path d="M9 4v14M15 6v14"/>'), M.map],
  ['intel', 'Intelligence workspace', ic('<path d="M4 19V5M4 19h16M8 15l4-5 3 3 5-6"/>'), M.intel],
  ['research', 'Research', ic('<path d="M4 4h12l4 4v12H4z"/><path d="M8 12h8M8 16h5"/>'), M.research],
  ['library', 'Library', ic('<path d="M5 4v16M10 4v16M15 5l4 15"/>'), M.library],
  ['theory', 'Theory lab', ic('<circle cx="6" cy="6" r="2.5"/><circle cx="18" cy="6" r="2.5"/><circle cx="12" cy="18" r="2.5"/><path d="M8 7l3 9M16 7l-3 9M8.5 6h7"/>'), M.theory],
  ['forecast', 'Conflict and forecasting', ic('<path d="M3 20h18M6 16l4-6 4 3 5-8"/><circle cx="19" cy="5" r="1.5"/>'), M.forecast],
  ['early', 'Early Warning Centre', ic('<path d="M12 3 2 20h20z"/><path d="M12 10v4M12 17h.01"/>'), M.early],
  ['writing', 'Writing studio', ic('<path d="M4 20h4L19 9l-4-4L4 16z"/>'), M.writing],
  ['assistant', 'AI assistant', ic('<rect x="4" y="5" width="16" height="12" rx="2"/><path d="M8 21h8M9 10h.01M15 10h.01M9 13h6"/>'), M.assistant],
  ['progress', 'Progress', ic('<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>'), M.progress],
  ['sep'],
  ['data', 'Data and backup', ic('<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 1.7 3.6 3 8 3s8-1.3 8-3V5M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3"/>'), M.data],
  ['status', 'Feature status', ic('<circle cx="12" cy="12" r="9"/><path d="M12 8v5M12 16h.01"/>'), M.status]
];
const app = RO.app = {};
const route = () => { const h = location.hash.slice(1); return NAV.find(n => n[0] === h && n[3]) ? h : 'dashboard'; };
app.render = () => {
  const r = route(), main = $('main');
  $$('aside a.nav').forEach(a => a.setAttribute('aria-current', a.dataset.r === r ? 'page' : 'false'));
  M.noLive = false;
  const y = window.scrollY, same = app._last === r; app._last = r;
  try { main.innerHTML = ''; NAV.find(n => n[0] === r)[3](main); }
  catch (e) { console.error(e); main.innerHTML = `<div class="notice bad"><b>Something went wrong showing this page.</b> ${esc(e.message)}. Your data is safe. Try another section, or download a backup from Data and backup.</div>`; }
  if (same) window.scrollTo(0, y);
  RO.datalists();
};
const live = RO.u.debounce(() => { if (M.noLive || document.querySelector('dialog[open]')) { app._pending = true; return; } app.render(); }, 250);
document.addEventListener('close', () => { if (app._pending && !document.querySelector('dialog[open]')) { app._pending = false; live(); } }, true);
const badge = () => { const b = $('#storebadge'); if (!b) return; const m = RO.store.mode; b.innerHTML = m === 'db' ? '<i class="on"></i>Saved to private app storage' : m === 'local' ? '<i class="warn"></i>Saved in this browser only' : '<i></i>Connecting to storage…'; };

const boot = async () => {
  $('aside nav').innerHTML = NAV.map(n => n[0] === 'sep' ? '<div class="navsep"></div>' : `<a class="nav" href="#${n[0]}" data-r="${n[0]}">${n[2]}<span>${esc(n[1])}</span></a>`).join('');
  $('#menu').onclick = () => document.body.classList.toggle('navopen');
  $('aside').addEventListener('click', e => { if (e.target.closest('a')) document.body.classList.remove('navopen'); });
  window.addEventListener('hashchange', () => { if (M.noLive && M.flush) M.flush(); M._doc = null; app.render(); window.scrollTo(0, 0); });
  RO.store.on(() => { badge(); live(); });
  $('main').innerHTML = '<p class="mut">Loading your research data…</p>';
  badge();
  window.claude?.use?.('downloads').then(d => { RO.ui.downloads = d; }).catch(() => {});
  await RO.store.init();
  badge(); app.render();
};
boot();
})();
