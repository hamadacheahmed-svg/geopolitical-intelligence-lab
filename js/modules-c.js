/* Research OS — global upgrade: intelligence centre, world map, profiles from world list, theory lab, risk matrix, data providers, regression, Excel import, feature status */
(() => {
const { esc, $, $$, fmtD, daysUntil } = RO.u;
const st = RO.store, UI = RO.ui, tag = RO.tagHTML, M = RO.modules, SS = RO.stats;

/* ---------- shared geographic filter ---------- */
const gf = M._gf ||= { region: '', sub: '', country: '', theme: '' };
const inScope = (countryId, f = gf) => {
  if (!f.region && !f.sub && !f.country) return true;
  if (f.country) return countryId === f.country;
  const p = st.get('countries', countryId); const r = RO.regionOf(p);
  return (!f.region || r.region === f.region) && (!f.sub || r.sub === f.sub);
};
M.inScope = inScope;
const filterBar = (f, onChange, withTheme = true) => {
  const C = st.list('countries').sort((a, b) => a.name.localeCompare(b.name));
  const subs = f.region ? RO.SUBS[f.region] : RO.SUBREGIONS;
  const html = `<div class="toolbar" data-gf>
    <label class="f"><span>Region</span><select data-g="region"><option value="">All regions</option>${RO.REGIONS.map(r => `<option${f.region === r ? ' selected' : ''}>${esc(r)}</option>`).join('')}</select></label>
    <label class="f"><span>Subregion</span><select data-g="sub"><option value="">All subregions</option>${subs.map(r => `<option${f.sub === r ? ' selected' : ''}>${esc(r)}</option>`).join('')}</select></label>
    <label class="f"><span>Profile</span><select data-g="country"><option value="">All profiles</option>${C.map(c => `<option value="${esc(c.id)}"${f.country === c.id ? ' selected' : ''}>${esc(c.name)}</option>`).join('')}</select></label>
    ${withTheme ? `<label class="f"><span>Theme</span><select data-g="theme"><option value="">All themes</option>${RO.THEMES.map(t => `<option${f.theme === t ? ' selected' : ''}>${esc(t)}</option>`).join('')}</select></label>` : ''}</div>`;
  const wire = root => $$('[data-g]', root).forEach(s => s.onchange = () => { f[s.dataset.g] = s.value; if (s.dataset.g === 'region') f.sub = ''; onChange(); });
  return { html, wire };
};

/* ---------- global intelligence centre ---------- */
M.centre = root => {
  const fb = filterBar(gf, () => M.centre(root));
  const E = st.list('events').filter(e => inScope(e.country) && (!gf.theme || e.theme === gf.theme));
  const R = st.list('risks').filter(r => inScope(r.country) && (!gf.theme || r.theme === gf.theme));
  const P = st.list('countries').filter(c => inScope(c.id));
  const Rel = st.list('relations').filter(r => { const a = RO.partyCountry(r.a), b = RO.partyCountry(r.b); return inScope(a?.id) || inScope(b?.id); });
  const I = st.list('indicators').filter(i => i.kind === 'Early warning' && inScope(i.country));
  const T = st.list('targets').filter(t => t.status === 'Open' && inScope(t.country));
  const byTheme = RO.THEMES.map(t => ({ label: t, v: E.filter(e => e.theme === t).length })).filter(x => x.v);
  const byRegion = RO.REGIONS.map(r => ({ label: r, v: E.filter(e => RO.regionOf(st.get('countries', e.country)).region === r).length })).filter(x => x.v);
  const byClass = RO.CLASS.map(c => ({ label: c, v: E.filter(e => e.cls === c).length, color: { 'Verified event': 'var(--ok)', 'Analytical assessment': 'var(--warn)', 'Forecast': 'var(--acc)', 'Unverified report': 'var(--bad)' }[c] }));
  const latest = E.slice().sort((a, b) => (b.date || '').localeCompare(a.date || '')).slice(0, 12);
  const watch = P.filter(p => p.watch === 'High' || p.watch === 'Elevated').sort((a, b) => (a.watch === 'High' ? -1 : 1));
  root.innerHTML = `<div class="phead"><div><h1>Global intelligence centre</h1><p>A worldwide view of the events, assessments, risks and relationships <b>you have recorded</b>. No live news or data feed is connected, so nothing appears here unless you or an import put it there.</p></div><div class="btns"><a href="#intel"><button>Record an event</button></a><a href="#map"><button class="pri">Open world map</button></a></div></div>
   ${fb.html}
   <div class="kpis"><div class="kpi"><b>${E.length}</b><span>events and assessments</span></div><div class="kpi"><b>${E.filter(e => e.cls === 'Verified event').length}</b><span>verified events</span></div><div class="kpi"><b>${P.length}</b><span>profiles in scope</span></div><div class="kpi"><b>${R.filter(r => r.score >= 15).length}</b><span>high risks (L×I ≥ 15)</span></div><div class="kpi"><b>${I.filter(i => i.status === 'Observed').length}</b><span>warning indicators observed</span></div><div class="kpi"><b>${T.length}</b><span>open forecasts</span></div></div>
   <div class="grid g3">
    <div class="panel"><h3>By theme</h3>${byTheme.length ? RO.chart.bars(byTheme, Math.max(...byTheme.map(x => x.v)), v => v) : '<p class="small mut">No themed events in scope.</p>'}</div>
    <div class="panel"><h3>By region</h3>${byRegion.length ? RO.chart.bars(byRegion, Math.max(...byRegion.map(x => x.v)), v => v) : '<p class="small mut">No events linked to profiles in scope.</p>'}</div>
    <div class="panel"><h3>Evidence status</h3>${RO.chart.bars(byClass, Math.max(1, ...byClass.map(x => x.v)), v => v)}<p class="tiny dim" style="margin-top:6px">Keep facts, assessments and forecasts in proportion: a picture built mostly on unverified reports is weak.</p></div>
    <div class="panel wide"><h3>Latest entries <a class="tiny" href="#intel">All</a></h3>${latest.length ? `<ul class="list">${latest.map(e => `<li><span>${RO.classTag(e.cls)} <b class="small">${esc(e.title)}</b><br><span class="tiny dim">${esc(st.get('countries', e.country)?.name || 'No profile')} · ${esc(e.theme || 'No theme')}${e.source ? ' · ' + esc(e.source) : ''}</span></span><span class="tiny mut" style="white-space:nowrap">${esc(fmtD(e.date))}</span></li>`).join('')}</ul>` : '<p class="small mut">Nothing recorded in this scope.</p>'}</div>
    <div class="panel"><h3>Watchlist</h3>${watch.length ? `<ul class="list">${watch.map(p => `<li><a href="#" data-brief="${esc(p.id)}">${esc(p.name)}</a>${p.watch === 'High' ? tag('High', 'b-hi') : tag('Elevated', 'b-ass')}</li>`).join('')}</ul>` : '<p class="small mut">Set a watch level on profiles to build a watchlist.</p>'}</div>
    <div class="panel wide"><h3>Risk matrix</h3>${M.riskMatrix(R)}</div>
    <div class="panel"><h3>Relationships changing</h3>${Rel.filter(r => r.trend === 'Deteriorating' || r.trend === 'Improving').length ? `<ul class="list">${Rel.filter(r => r.trend === 'Deteriorating' || r.trend === 'Improving').map(r => `<li><span class="small">${esc(RO.schemas.relations.title(r))}<br><span class="tiny dim">${esc(r.domain)} · ${r.basis === 'Documented relationship' ? 'documented' : 'interpretation'}</span></span>${r.trend === 'Deteriorating' ? tag('Deteriorating', 'b-unv') : tag('Improving', 'b-ver')}</li>`).join('')}</ul>` : '<p class="small mut">No improving or deteriorating relationships recorded.</p>'}</div>
   </div>`;
  fb.wire(root);
  root.onclick = e => { const b = e.target.closest('[data-brief]'); if (b) { e.preventDefault(); M.countryBrief(st.get('countries', b.dataset.brief)); } const c = e.target.closest('[data-risk]'); if (c) UI.editRecord('risks', st.get('risks', c.dataset.risk)); };
};
M.riskMatrix = R => {
  if (!R.length) return '<p class="small mut">No risk assessments in scope. Add them in the Conflict and forecasting lab.</p>';
  const cell = (l, i) => R.filter(r => +r.likelihood === l && +r.impact === i);
  const col = s => s >= 15 ? 'rgba(255,107,122,.28)' : s >= 8 ? 'rgba(240,179,74,.22)' : 'rgba(90,169,255,.12)';
  return `<div class="tablewrap"><table class="data heat" style="table-layout:fixed;min-width:420px"><thead><tr><th style="width:70px">Likelihood</th>${[1, 2, 3, 4, 5].map(i => `<th>Impact ${i}</th>`).join('')}</tr></thead><tbody>${[5, 4, 3, 2, 1].map(l => `<tr><th>${l}</th>${[1, 2, 3, 4, 5].map(i => `<td style="background:${col(l * i)};text-align:left;white-space:normal;vertical-align:top;height:52px">${cell(l, i).map(r => `<button class="link tiny" style="display:block;text-align:left;padding:2px" data-risk="${esc(r.id)}">${esc(r.title)}</button>`).join('')}</td>`).join('')}</tr>`).join('')}</tbody></table></div><p class="tiny dim" style="margin-top:6px">Judgements, not measurements. Each sits at your rated likelihood and impact.</p>`;
};

/* ---------- interactive world map ---------- */
const NE = (lon, lat) => { const m = RO.MAP, l = lon * Math.PI / 180, p = lat * Math.PI / 180, p2 = p * p, p4 = p2 * p2;
  return [m.tx + m.scale * l * (0.8707 - 0.131979 * p2 + p4 * (-0.013791 + p4 * (0.003971 * p2 - 0.001529 * p4))), m.ty - m.scale * p * (1.007226 + p2 * (0.015085 + p4 * (-0.044475 + 0.028874 * p2 - 0.005916 * p4)))]; };
M.map = root => {
  const ms = M._ms ||= { mode: 'events', ind: '', theme: '', cls: '', from: '', to: '', rel: true, sel: '', vb: [0, 0, RO.MAP.W, RO.MAP.H] };
  const profByIso = {}; st.list('countries').forEach(c => { if (c.iso) profByIso[c.iso] = c; });
  const E = st.list('events').filter(e => (!ms.theme || e.theme === ms.theme) && (!ms.cls || e.cls === ms.cls) && (!ms.from || e.date >= ms.from) && (!ms.to || e.date <= ms.to));
  const evBy = {}; E.forEach(e => { const p = st.get('countries', e.country); if (p?.iso) (evBy[p.iso] ||= []).push(e); });
  const pins = E.filter(e => isFinite(parseFloat(e.lat)) && isFinite(parseFloat(e.lon)) && e.lat !== '' && e.lon !== '');
  const indNames = [...new Set(st.list('indicators').filter(i => i.value !== '' && i.value != null).map(i => i.name))].sort();
  if (ms.mode === 'indicator' && !indNames.includes(ms.ind)) ms.ind = indNames[0] || '';
  const indBy = {}; if (ms.mode === 'indicator') st.list('indicators').filter(i => i.name === ms.ind && i.value !== '' && i.value != null).forEach(i => { const p = st.get('countries', i.country); if (p?.iso) indBy[p.iso] = i; });
  const indVals = Object.values(indBy).map(i => +i.value); const iMin = Math.min(...indVals), iMax = Math.max(...indVals);
  const riskBy = {}; st.list('risks').forEach(r => { const p = st.get('countries', r.country); if (p?.iso) riskBy[p.iso] = Math.max(riskBy[p.iso] || 0, r.score || 0); });
  const maxEv = Math.max(1, ...Object.values(evBy).map(a => a.length));
  const fill = iso => {
    const p = profByIso[iso];
    if (ms.mode === 'profiles') return p ? (p.watch === 'High' ? '#a43a4b' : p.watch === 'Elevated' ? '#8a6a2b' : '#2c5a8f') : '#1d2838';
    if (ms.mode === 'events') { const n = evBy[iso]?.length || 0; return n ? `rgba(90,169,255,${.25 + .7 * n / maxEv})` : (p ? '#24334a' : '#1d2838'); }
    if (ms.mode === 'risk') { const s = riskBy[iso]; return s == null ? '#1d2838' : s >= 15 ? '#a43a4b' : s >= 8 ? '#8a6a2b' : '#2c5a8f'; }
    if (ms.mode === 'indicator') { const i = indBy[iso]; if (!i) return '#1d2838'; const t = iMax > iMin ? (i.value - iMin) / (iMax - iMin) : .5; return `rgba(240,179,74,${.2 + .75 * t})`; }
  };
  const relLines = ms.rel ? st.list('relations').map(r => { const a = RO.partyCountry(r.a), b = RO.partyCountry(r.b); const sa = RO.MAP.shapes.find(s => s[0] === a?.iso), sb = RO.MAP.shapes.find(s => s[0] === b?.iso); return sa && sb && sa !== sb ? { r, a: sa, b: sb } : null; }).filter(Boolean) : [];
  const relCol = r => ({ Alliance: '#4fc3a1', Cooperative: '#4fc3a1', Neutral: '#93a1b5', Competitive: '#f0b34a', Strained: '#f0b34a', Hostile: '#ff6b7a', 'Armed conflict': '#ff6b7a' })[r.state] || '#93a1b5';
  const legend = { profiles: [['#2c5a8f', 'Profiled'], ['#8a6a2b', 'Elevated watch'], ['#a43a4b', 'High watch'], ['#1d2838', 'No profile']], events: [['rgba(90,169,255,.35)', 'Few events'], ['rgba(90,169,255,.95)', 'Most events'], ['#24334a', 'Profiled, no events']], risk: [['#2c5a8f', 'Highest risk < 8'], ['#8a6a2b', '8–14'], ['#a43a4b', '15–25'], ['#1d2838', 'No risk assessed']], indicator: [['rgba(240,179,74,.2)', 'Lowest ' + (isFinite(iMin) ? iMin : '')], ['rgba(240,179,74,.95)', 'Highest ' + (isFinite(iMax) ? iMax : '')], ['#1d2838', 'No value recorded']] }[ms.mode];
  root.innerHTML = `<div class="phead"><div><h1>World map</h1><p>Explore countries and open their profiles. Everything shown comes from your records: events appear at the coordinates your source gives, or are counted at country level when it gives none. No locations are invented.</p></div></div>
   <div class="toolbar">
    <label class="f"><span>Colour by</span><select data-m="mode">${[['events', 'Recorded events'], ['profiles', 'Profiles and watch level'], ['risk', 'Highest risk score'], ['indicator', 'An indicator you recorded']].map(([v, l]) => `<option value="${v}"${ms.mode === v ? ' selected' : ''}>${l}</option>`).join('')}</select></label>
    ${ms.mode === 'indicator' ? `<label class="f"><span>Indicator</span><select data-m="ind">${indNames.length ? indNames.map(n => `<option${ms.ind === n ? ' selected' : ''}>${esc(n)}</option>`).join('') : '<option value="">No indicator values recorded</option>'}</select></label>` : ''}
    <label class="f"><span>Theme</span><select data-m="theme"><option value="">All themes</option>${RO.THEMES.map(t => `<option${ms.theme === t ? ' selected' : ''}>${esc(t)}</option>`).join('')}</select></label>
    <label class="f"><span>Classification</span><select data-m="cls"><option value="">All</option>${RO.CLASS.map(t => `<option${ms.cls === t ? ' selected' : ''}>${esc(t)}</option>`).join('')}</select></label>
    <label class="f"><span>From</span><input type="date" data-m="from" value="${esc(ms.from)}"></label><label class="f"><span>To</span><input type="date" data-m="to" value="${esc(ms.to)}"></label>
    <label class="chk small" style="align-self:center"><input type="checkbox" data-m="rel"${ms.rel ? ' checked' : ''}><span>Relationships</span></label>
    <label class="f grow"><span>Find a country</span><input type="search" list="dl-geo" data-find placeholder="Type a name"></label>
   </div>
   <div class="split"><div class="panel" style="padding:8px;position:relative">
     <div class="btns" style="position:absolute;right:12px;top:12px;z-index:2"><button class="icon" data-z="1" aria-label="Zoom in">+</button><button class="icon" data-z="-1" aria-label="Zoom out">−</button><button data-z="0">Reset</button></div>
     <svg data-svg viewBox="${ms.vb.join(' ')}" style="width:100%;height:auto;display:block;background:#0a1220;border-radius:6px;touch-action:none;cursor:grab" role="img" aria-label="World map">
      <g>${RO.MAP.shapes.map(s => `<path d="${s[2]}" fill="${s[0] ? fill(s[0]) : '#161f2d'}" stroke="${ms.sel && s[0] === ms.sel ? '#fff' : '#0d1420'}" stroke-width="${ms.sel && s[0] === ms.sel ? 1.2 : .4}" vector-effect="non-scaling-stroke" ${s[0] ? `data-iso="${s[0]}" style="cursor:pointer"` : ''}><title>${esc(s[0] ? (RO.geoByIso(s[0])?.name || s[1]) : s[1] + ' (disputed or not separately listed)')}${evBy[s[0]] ? ' · ' + evBy[s[0]].length + ' events' : ''}${indBy[s[0]] ? ' · ' + indBy[s[0]].value + ' ' + (indBy[s[0]].unit || '') : ''}</title></path>`).join('')}</g>
      <g>${relLines.map(l => `<line x1="${l.a[3]}" y1="${l.a[4]}" x2="${l.b[3]}" y2="${l.b[4]}" stroke="${relCol(l.r)}" stroke-width="1.4" stroke-dasharray="${l.r.basis === 'Analytical interpretation' ? '4 3' : ''}" vector-effect="non-scaling-stroke" opacity=".85"><title>${esc(RO.schemas.relations.title(l.r))}: ${esc(l.r.state)} (${esc(l.r.basis)})</title></line>`).join('')}</g>
      <g>${pins.map(e => { const [x, y] = NE(+e.lon, +e.lat); return `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="3" fill="#fff" stroke="#e4002b" stroke-width="1.5" vector-effect="non-scaling-stroke" data-ev="${esc(e.id)}" style="cursor:pointer"><title>${esc(e.title)} (${esc(fmtD(e.date))}, ${esc(e.cls)})</title></circle>`; }).join('')}</g>
     </svg>
     <div class="legend" style="margin:8px 4px 0">${legend.map(([c, l]) => `<span><i style="display:inline-block;width:12px;height:12px;background:${c};border-radius:2px;vertical-align:-2px;margin-right:5px;border:1px solid var(--line2)"></i>${esc(l)}</span>`).join('')}${ms.rel ? '<span>Solid line: documented relationship · dashed: interpretation</span>' : ''}${pins.length ? '<span>White pins: events with source coordinates</span>' : ''}</div>
     <p class="tiny dim" style="margin:6px 4px 0">Boundaries: Natural Earth 1:110m (public domain). Small states and some territories are too small to show at this scale: use Find. Disputed areas drawn by Natural Earth are shown in dark grey without implying a position.</p>
   </div><div class="panel" data-side></div></div>`;
  const svg = $('[data-svg]', root), side = $('[data-side]', root);
  const drawSide = () => {
    const g = RO.geoByIso(ms.sel);
    if (!g) { side.innerHTML = `<h3>Select a country</h3><p class="small mut">Click a country to see its profile, recorded events, relationships and risks.</p><h4 style="margin-top:12px">Coverage</h4><p class="small">${st.list('countries').filter(c => c.iso).length} of ${RO.geoList().length} countries and territories profiled. ${E.length} events match the filters; ${pins.length} have source coordinates.</p>`; return; }
    const p = profByIso[g.iso]; const ev = (evBy[g.iso] || []).sort((a, b) => b.date.localeCompare(a.date));
    const rel = p ? st.list('relations').filter(r => RO.partyCountry(r.a)?.id === p.id || RO.partyCountry(r.b)?.id === p.id) : [];
    const rk = p ? st.list('risks').filter(r => r.country === p.id).sort((a, b) => b.score - a.score) : [];
    side.innerHTML = `<h3>${esc(g.name)}</h3><p class="small mut">${esc(g.region)} › ${esc(g.sub)} · ${esc(g.iso)}${g.independent ? '' : ' · territory'}</p>
     ${p ? `<div class="btns" style="margin:8px 0"><button class="pri" data-brief>Open analytical profile</button><button data-edit>Edit</button></div>${p.watch ? tag('Watch: ' + p.watch, p.watch === 'High' ? 'b-hi' : '') : ''} ${tag((p.evq || 'Not yet assessed').split(':')[0])} ${p.reviewed ? `<span class="tiny dim">reviewed ${esc(fmtD(p.reviewed))}</span>` : ''}` : `<p class="small">No profile yet.</p><button class="pri" data-create>Create profile</button>`}
     <h4 style="margin-top:14px">Recorded events (${ev.length})</h4>${ev.length ? `<ul class="list">${ev.slice(0, 8).map(e => `<li><span class="small">${RO.classTag(e.cls)} ${esc(e.title)}</span><span class="tiny dim">${esc(fmtD(e.date))}</span></li>`).join('')}</ul>` : '<p class="small mut">None match the filters.</p>'}
     ${rel.length ? `<h4 style="margin-top:10px">Relationships</h4><ul class="list">${rel.map(r => `<li class="small">${esc(RO.schemas.relations.title(r))}<span>${esc(r.state)}</span></li>`).join('')}</ul>` : ''}
     ${rk.length ? `<h4 style="margin-top:10px">Risks</h4><ul class="list">${rk.map(r => `<li class="small">${esc(r.title)}<span>${esc(r.score)}</span></li>`).join('')}</ul>` : ''}
     ${p ? `<div class="btns" style="margin-top:12px"><button data-addev>Record event</button><button data-addrisk>Add risk</button></div>` : ''}`;
    $('[data-brief]', side)?.addEventListener('click', () => M.countryBrief(p));
    $('[data-edit]', side)?.addEventListener('click', () => UI.editRecord('countries', p));
    $('[data-create]', side)?.addEventListener('click', () => UI.editRecord('countries', null, { preset: { name: g.name, iso: g.iso, region: g.region, subregion: g.sub, kind: g.independent ? 'Country' : 'Territory' } }));
    $('[data-addev]', side)?.addEventListener('click', () => UI.editRecord('events', null, { preset: { country: p.id } }));
    $('[data-addrisk]', side)?.addEventListener('click', () => UI.editRecord('risks', null, { preset: { country: p.id } }));
  };
  drawSide();
  $$('[data-m]', root).forEach(el => el.onchange = () => { ms[el.dataset.m] = el.type === 'checkbox' ? el.checked : el.value; M.map(root); });
  $('[data-find]', root).onchange = e => { const q = e.target.value.trim().toLowerCase(); const g = RO.geoList().find(x => x.name.toLowerCase() === q) || RO.geoList().find(x => x.name.toLowerCase().startsWith(q)); if (g) { ms.sel = g.iso; M.map(root); } else UI.toast('No country or territory by that name in the reference list.', 'err'); };
  /* pan and zoom by viewBox */
  const setVB = () => svg.setAttribute('viewBox', ms.vb.join(' '));
  const zoom = (k, cx, cy) => { const [x, y, w, h] = ms.vb; const nw = Math.min(RO.MAP.W, Math.max(60, w / k)), nh = nw * RO.MAP.H / RO.MAP.W; cx ??= x + w / 2; cy ??= y + h / 2; ms.vb = [cx - (cx - x) * nw / w, cy - (cy - y) * nh / h, nw, nh]; setVB(); };
  $$('[data-z]', root).forEach(b => b.onclick = () => { const z = +b.dataset.z; if (!z) { ms.vb = [0, 0, RO.MAP.W, RO.MAP.H]; setVB(); } else zoom(z > 0 ? 1.6 : 1 / 1.6); });
  const toMap = e => { const r = svg.getBoundingClientRect(); return [ms.vb[0] + (e.clientX - r.left) / r.width * ms.vb[2], ms.vb[1] + (e.clientY - r.top) / r.height * ms.vb[3]]; };
  svg.addEventListener('wheel', e => { e.preventDefault(); const [cx, cy] = toMap(e); zoom(e.deltaY < 0 ? 1.25 : 0.8, cx, cy); }, { passive: false });
  let drag = null, moved = false;
  svg.addEventListener('pointerdown', e => { drag = { x: e.clientX, y: e.clientY, vb: ms.vb.slice() }; moved = false; });
  svg.addEventListener('pointermove', e => { if (!drag) return; const r = svg.getBoundingClientRect(); const dx = (e.clientX - drag.x) / r.width * ms.vb[2], dy = (e.clientY - drag.y) / r.height * ms.vb[3]; if (Math.abs(e.clientX - drag.x) + Math.abs(e.clientY - drag.y) > 4) { moved = true; ms.vb = [drag.vb[0] - dx, drag.vb[1] - dy, ms.vb[2], ms.vb[3]]; setVB(); } });
  window.addEventListener('pointerup', () => { drag = null; }, { once: true });
  svg.addEventListener('pointerup', () => { drag = null; });
  svg.addEventListener('click', e => { if (moved) return; const ev = e.target.closest('[data-ev]'); if (ev) { UI.editRecord('events', st.get('events', ev.dataset.ev)); return; } const p = e.target.closest('[data-iso]'); if (p) { ms.sel = p.dataset.iso; M.map(root); } });
};

/* add profiles from the world reference list */
M.addFromWorld = () => {
  const have = new Set(st.list('countries').map(c => c.iso).filter(Boolean));
  const b = document.createElement('div');
  b.innerHTML = `<p class="small mut">Creates empty, structured profiles with name, ISO code, region and subregion filled in from the reference list. All analytical content is left for you to research and write. Organisations can be added as profiles too.</p>
   <div class="toolbar"><label class="f grow"><span class="sr">Search</span><input type="search" data-q placeholder="Search countries, territories and organisations"></label><label class="f"><span class="sr">Region</span><select data-r><option value="">All regions</option>${RO.REGIONS.map(r => `<option>${esc(r)}</option>`).join('')}</select></label></div><div data-l style="max-height:50vh;overflow:auto"></div>`;
  const d = UI.dialog({ title: 'Add profiles from the world list', body: b, wide: true });
  $('.df', d).innerHTML = '<span class="small mut" data-n>0 selected</span><button class="pri" data-go>Create profiles</button>';
  const sel = new Set();
  const draw = () => {
    const q = $('[data-q]', b).value.toLowerCase(), r = $('[data-r]', b).value;
    const G = RO.geoList().filter(g => (!q || g.name.toLowerCase().includes(q) || g.iso.toLowerCase() === q) && (!r || g.region === r)).sort((a, z) => a.name.localeCompare(z.name));
    const O = RO.ORGS.filter(o => !r && (!q || (o[0] + ' ' + o[1]).toLowerCase().includes(q)));
    $('[data-l]', b).innerHTML = (O.length ? `<h4 style="margin:6px 0">Organisations</h4>${O.map(o => { const k = 'org:' + o[0]; const exists = st.list('countries').some(c => c.name === o[1]); return `<label class="chk small"><input type="checkbox" data-k="${esc(k)}"${sel.has(k) || exists ? ' checked' : ''}${exists ? ' disabled' : ''}><span>${esc(o[1])} (${esc(o[0])})${exists ? ' <span class="dim">already profiled</span>' : ''}</span></label>`; }).join('')}<h4 style="margin:10px 0 6px">Countries and territories</h4>` : '') +
      G.map(g => `<label class="chk small"><input type="checkbox" data-k="${g.iso}"${sel.has(g.iso) || have.has(g.iso) ? ' checked' : ''}${have.has(g.iso) ? ' disabled' : ''}><span>${esc(g.name)} <span class="dim">${esc(g.sub)}${g.independent ? '' : ' · territory'}${have.has(g.iso) ? ' · already profiled' : ''}</span></span></label>`).join('');
  };
  b.addEventListener('input', e => { if (e.target.matches('[data-q]')) draw(); });
  b.addEventListener('change', e => { if (e.target.matches('[data-r]')) draw(); const k = e.target.dataset.k; if (k) { e.target.checked ? sel.add(k) : sel.delete(k); $('[data-n]', d).textContent = sel.size + ' selected'; } });
  $('[data-go]', d).onclick = async () => {
    if (!sel.size) { UI.toast('Select at least one.', 'err'); return; }
    $('[data-go]', d).disabled = true; let n = 0;
    try { for (const k of sel) { if (k.startsWith('org:')) { const o = RO.ORGS.find(x => x[0] === k.slice(4)); await st.put('countries', { name: o[1], kind: 'International organisation', region: 'Global and transregional', subregion: 'Global', tags: [o[0]], evq: 'Not yet assessed' }, { silent: true }); } else { const g = RO.geoByIso(k); await st.put('countries', { name: g.name, iso: g.iso, region: g.region, subregion: g.sub, kind: g.independent ? 'Country' : 'Territory', evq: 'Not yet assessed' }, { silent: true }); } n++; }
      st.log('Created', 'countries', n + ' profiles from the world list'); UI.toast(n + ' profiles created.', 'ok'); d.close(); }
    catch (e) { UI.toast(e.message, 'err'); $('[data-go]', d).disabled = false; }
  };
  draw();
};

/* ---------- theory laboratory ---------- */
M.theory = root => M.tabbed(root, { key: 'theory', title: 'Theory laboratory', intro: 'Compare the main frameworks of International Relations and apply them to cases. The summaries are short teaching notes written for this app; read the key works themselves before relying on them.',
  tabs: [
    { id: 'frameworks', label: 'Frameworks', render: h => {
      h.innerHTML = `<div class="cards">${RO.THEORIES.map((t, i) => `<div class="card"><h4>${esc(t.n)}</h4><p class="small">${esc(t.core)}</p><p class="tiny dim" style="margin:0 0 6px"><b>Key works:</b> ${t.works.map(w => esc(w[0].split('\n').map(RO.harvard.surname).join(', ') + ' (' + w[1] + ')')).join('; ')}</p><div class="btns"><button class="link" data-more="${i}">Details</button><button class="link" data-apply="${i}">Apply to a case</button></div></div>`).join('')}</div>`;
      h.onclick = e => {
        const m = e.target.closest('[data-more]'), a = e.target.closest('[data-apply]');
        if (a) UI.editRecord('theoryapps', null, { preset: { theory: RO.THEORIES[+a.dataset.apply].n } });
        if (!m) return; const t = RO.THEORIES[+m.dataset.more];
        const d = UI.dialog({ title: t.n, body: `<p>${esc(t.core)}</p><table class="data" style="margin:10px 0"><tbody>${[['Main actors', t.actors], ['What drives behaviour', t.drivers], ['View of conflict', t.conflict], ['View of cooperation', t.coop], ['Typical method', t.method], ['Common critique', t.critique]].map(([k, v]) => `<tr><th style="white-space:normal;width:30%">${k}</th><td style="white-space:normal">${esc(v)}</td></tr>`).join('')}</tbody></table><h4>Key works</h4>${t.works.map(w => `<div class="ref">${RO.harvard(workRec(w)).html}</div>`).join('')}<p class="tiny dim">Details given from standard bibliographic records; confirm the edition you use.</p>` });
        $('.df', d).innerHTML = '<span></span><button class="pri">Add key works to my library</button>';
        $('.df button', d).onclick = async () => { let n = 0; for (const w of t.works) { const r = workRec(w); if (st.list('sources').some(s => s.title === r.title)) continue; await st.put('sources', { ...r, verify: 'Not yet verified', theories: [t.n], read: 'To read' }, { silent: true }); n++; } st.log('Created', 'sources', n + ' key works for ' + t.n); UI.toast(n ? n + ' added to library as “Not yet verified”.' : 'Already in your library.', 'ok'); d.close(); };
      };
    } },
    { id: 'compare', label: 'Compare theories', render: h => {
      const dims = [['actors', 'Main actors'], ['drivers', 'What drives behaviour'], ['conflict', 'View of conflict'], ['coop', 'View of cooperation'], ['method', 'Typical method'], ['critique', 'Common critique']];
      const sel = M._tc ||= [0, 1, 3];
      h.innerHTML = `<p class="small mut">Pick up to four frameworks to compare side by side.</p><div class="btns" style="margin-bottom:12px">${RO.THEORIES.map((t, i) => `<label class="chk small" style="padding:4px 8px;border:1px solid var(--line);border-radius:6px"><input type="checkbox" data-i="${i}"${sel.includes(i) ? ' checked' : ''}><span>${esc(t.n)}</span></label>`).join('')}</div>
       <div class="tablewrap"><table class="data"><thead><tr><th></th>${sel.map(i => `<th style="white-space:normal">${esc(RO.THEORIES[i].n)}</th>`).join('')}</tr></thead><tbody>${dims.map(([k, l]) => `<tr><th style="white-space:normal">${l}</th>${sel.map(i => `<td style="white-space:normal;min-width:180px">${esc(RO.THEORIES[i][k])}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
      h.onchange = e => { const i = +e.target.dataset.i; if (e.target.checked) { if (sel.length >= 4) { e.target.checked = false; UI.toast('Compare up to four at a time.', 'err'); return; } sel.push(i); } else sel.splice(sel.indexOf(i), 1); M._tab.theory = 'compare'; RO.app.render(); };
    } },
    { id: 'apply', label: 'Applications', render: h => UI.entityView(h, { coll: 'theoryapps' }) },
    { id: 'cases', label: 'Case comparison', render: h => {
      const A = st.list('theoryapps'); const cases = [...new Set(A.map(a => a.case))].sort();
      if (!cases.length) { h.innerHTML = '<div class="empty">Apply two or more theories to the same case (Applications tab) to compare how each explains it.</div>'; return; }
      const c = M._case && cases.includes(M._case) ? M._case : cases[0];
      const L = A.filter(a => a.case === c);
      h.innerHTML = `<div class="toolbar"><label class="f"><span>Case</span><select data-c>${cases.map(x => `<option${x === c ? ' selected' : ''}>${esc(x)}</option>`).join('')}</select></label></div>
       <div class="tablewrap"><table class="data"><thead><tr><th></th>${L.map(a => `<th style="white-space:normal">${esc(a.theory)}</th>`).join('')}</tr></thead><tbody>${[['explanation', 'Explanation'], ['implications', 'Observable implications'], ['evidence', 'Evidence found'], ['fit', 'Fit'], ['limits', 'What it misses']].map(([k, l]) => `<tr><th style="white-space:normal">${l}</th>${L.map(a => `<td style="white-space:normal;min-width:200px">${k === 'fit' ? (a.fit === 'Strong' ? tag('Strong', 'b-ver') : a.fit === 'Weak' ? tag('Weak', 'b-unv') : esc(a.fit || '')) : esc(a[k] || '')}</td>`).join('')}</tr>`).join('')}</tbody></table></div>
       <p class="tiny dim" style="margin-top:8px">If every theory “fits”, the evidence is probably not discriminating between them. Look for observations that one theory predicts and another rules out.</p>`;
      $('[data-c]', h).onchange = e => { M._case = e.target.value; M._tab.theory = 'cases'; RO.app.render(); };
    } }] });
const workRec = w => { const r = { type: w[3], authors: w[0], year: w[1], title: w[2], place: w[4] || '', publisher: w[5] || '' }; if (w[3] === 'Journal article') Object.assign(r, { container: w[6], volume: w[7], issue: w[8], pages: w[9] }); return r; };

/* ---------- conflict lab additions ---------- */
M.risks = h => { h.innerHTML = '<div class="panel" style="margin-bottom:16px"><h3>Risk matrix</h3><div data-mx></div></div><div data-l></div>'; $('[data-mx]', h).innerHTML = M.riskMatrix(st.list('risks')); $('[data-mx]', h).onclick = e => { const c = e.target.closest('[data-risk]'); if (c) UI.editRecord('risks', st.get('risks', c.dataset.risk)); }; return UI.entityView($('[data-l]', h), { coll: 'risks' }); };
const PROVIDERS = [
  ['ACLED', 'Armed Conflict Location & Event Data', 'Political violence and protest events with dates, actors and coordinates.', 'https://acleddata.com', 'Registration and an access key are required. Export a CSV from the data export tool and import it under Datasets. Check ACLED’s terms on redistribution.'],
  ['UCDP', 'Uppsala Conflict Data Program', 'Organised violence: state-based, non-state and one-sided; the GED event dataset and conflict-year datasets.', 'https://ucdp.uu.se/downloads/', 'Free downloads in CSV. Use the version number (e.g. GED 25.1) in your dataset’s source field.'],
  ['V-Dem', 'Varieties of Democracy', 'Country-year indicators of democracy and governance.', 'https://www.v-dem.net/data/', 'Download the country-year CSV. The full file is large: select the columns and years you need in Python first.'],
  ['World Bank', 'World Development Indicators', 'Economic, social and governance indicators by country-year.', 'https://databank.worldbank.org', 'Export from DataBank as CSV, ideally in “long” format with country, year and value.'],
  ['UN data', 'UN statistical databases', 'Population, migration, refugees and other UN series (e.g. UN DESA, UNHCR).', 'https://data.un.org', 'Download CSV extracts. Record the series code and the date of download.'],
  ['Other', 'Other reputable institutions', 'For example the Correlates of War project, SIPRI, the Global Terrorism Database, Polity or the Fragile States Index.', '', 'Import any CSV or Excel export. Record the provider, version and licence.']
];
M.providers = h => {
  h.innerHTML = `<div class="notice"><b>No data provider is connected.</b> This app cannot reach outside websites, so it does not download data. The workflow is: download an export from the provider, then import it under Datasets as CSV or Excel. A live integration would need a backend service with your access keys (planned for the Next.js version).</div>
   <div class="cards">${PROVIDERS.map(p => `<div class="card"><h4>${esc(p[0])}</h4><p class="tiny dim" style="margin:0 0 6px">${esc(p[1])}</p><p class="small">${esc(p[2])}</p>${tag('Not connected: import exports', 'b-ass')}<p class="small mut" style="margin-top:8px">${esc(p[4])}</p>${p[3] ? `<p class="small"><a href="${esc(p[3])}" target="_blank" rel="noopener">${esc(p[3].replace('https://', ''))}</a></p>` : ''}</div>`).join('')}</div>
   <div class="panel" style="margin-top:16px"><h3>Preparing a country-year panel</h3><p class="small">Most early-warning work joins several sources on country and year. Use ISO3 codes as the join key (this app’s profiles store them). Lag predictors by at least one year so you only use information available before the outcome. Keep the last years aside as a test set, and score forecasts on it with the Accuracy tab.</p></div>`;
};

/* regression: OLS and logistic (IRLS) with standard errors */
const solve = (A, b) => { const n = A.length; const M2 = A.map((r, i) => [...r, ...b[i] !== undefined ? [b[i]] : []]); for (let c = 0; c < n; c++) { let p = c; for (let r = c + 1; r < n; r++) if (Math.abs(M2[r][c]) > Math.abs(M2[p][c])) p = r; [M2[c], M2[p]] = [M2[p], M2[c]]; if (Math.abs(M2[c][c]) < 1e-12) throw new Error('The predictors are perfectly collinear (or a column is constant). Remove one.'); for (let r = 0; r < n; r++) if (r !== c) { const f = M2[r][c] / M2[c][c]; for (let k = c; k < M2[r].length; k++) M2[r][k] -= f * M2[c][k]; } } return M2.map((r, i) => r.slice(n).map(v => v / r[i])); };
const inv = A => { const n = A.length; const I = A.map((r, i) => r.map((_, j) => +(i === j))); const M2 = A.map((r, i) => [...r, ...I[i]]); for (let c = 0; c < n; c++) { let p = c; for (let r = c + 1; r < n; r++) if (Math.abs(M2[r][c]) > Math.abs(M2[p][c])) p = r; [M2[c], M2[p]] = [M2[p], M2[c]]; if (Math.abs(M2[c][c]) < 1e-12) throw new Error('The predictors are perfectly collinear (or a column is constant). Remove one.'); const d = M2[c][c]; for (let k = 0; k < 2 * n; k++) M2[c][k] /= d; for (let r = 0; r < n; r++) if (r !== c) { const f = M2[r][c]; for (let k = 0; k < 2 * n; k++) M2[r][k] -= f * M2[c][k]; } } return M2.map(r => r.slice(n)); };
const normP = z => { const t = 1 / (1 + .2316419 * Math.abs(z)); const d = .3989423 * Math.exp(-z * z / 2); const p = d * t * (.3193815 + t * (-.3565638 + t * (1.781478 + t * (-1.821256 + t * 1.330274)))); return 2 * p; };
SS.ols = (X, y) => { const n = X.length, k = X[0].length; const XtX = Array.from({ length: k }, (_, i) => Array.from({ length: k }, (_, j) => X.reduce((s, r) => s + r[i] * r[j], 0))); const Xty = Array.from({ length: k }, (_, i) => X.reduce((s, r, t) => s + r[i] * y[t], 0)); const Vi = inv(XtX); const b = Vi.map(r => r.reduce((s, v, j) => s + v * Xty[j], 0)); const res = y.map((v, t) => v - X[t].reduce((s, x, j) => s + x * b[j], 0)); const sse = res.reduce((s, e) => s + e * e, 0), my = SS.mean(y), sst = y.reduce((s, v) => s + (v - my) ** 2, 0); const s2 = sse / (n - k); const se = Vi.map((r, i) => Math.sqrt(r[i] * s2)); return { b, se, z: b.map((v, i) => v / se[i]), p: b.map((v, i) => normP(v / se[i])), r2: 1 - sse / sst, adj: 1 - (1 - (1 - sse / sst)) * (n - 1) / (n - k), n, k }; };
SS.logit = (X, y) => { const n = X.length, k = X[0].length; let b = Array(k).fill(0), H; for (let it = 0; it < 50; it++) { const p = X.map(r => 1 / (1 + Math.exp(-r.reduce((s, x, j) => s + x * b[j], 0)))); const g = Array.from({ length: k }, (_, i) => X.reduce((s, r, t) => s + r[i] * (y[t] - p[t]), 0)); H = Array.from({ length: k }, (_, i) => Array.from({ length: k }, (_, j) => X.reduce((s, r, t) => s + r[i] * r[j] * p[t] * (1 - p[t]), 0))); const step = inv(H).map(r => r.reduce((s, v, j) => s + v * g[j], 0)); b = b.map((v, i) => v + step[i]); if (b.some(v => !isFinite(v))) throw new Error('The model did not converge, probably because a predictor perfectly separates the outcome.'); if (step.every(s => Math.abs(s) < 1e-8)) { H.ok = 1; break; } } if (!H.ok) throw new Error('The model did not converge in 50 iterations. Check for a predictor that perfectly separates the outcome, or rescale large predictors.'); const Vi = inv(H); const se = Vi.map((r, i) => Math.sqrt(r[i])); const p = X.map(r => 1 / (1 + Math.exp(-r.reduce((s, x, j) => s + x * b[j], 0)))); const ll = y.reduce((s, v, t) => s + (v ? Math.log(p[t]) : Math.log(1 - p[t])), 0); const ybar = SS.mean(y); const ll0 = y.reduce((s, v) => s + (v ? Math.log(ybar) : Math.log(1 - ybar)), 0); return { b, se, z: b.map((v, i) => v / se[i]), p: b.map((v, i) => normP(v / se[i])), pseudo: 1 - ll / ll0, n, k, fitted: p }; };
M.regression = async (out, ds, rows, numC) => {
  const s = M._rg ||= { y: '', xs: [], kind: 'ols' };
  if (!numC.includes(s.y)) s.y = numC[numC.length - 1]; s.xs = s.xs.filter(x => numC.includes(x) && x !== s.y); if (!s.xs.length) s.xs = numC.filter(c => c !== s.y).slice(0, 2);
  out.innerHTML = `<div class="panel"><h3>Regression</h3><div class="toolbar"><label class="f"><span>Model</span><select data-k><option value="ols"${s.kind === 'ols' ? ' selected' : ''}>Linear (OLS)</option><option value="logit"${s.kind === 'logit' ? ' selected' : ''}>Logistic (binary outcome)</option></select></label><label class="f"><span>Outcome</span><select data-y>${numC.map(c => `<option${c === s.y ? ' selected' : ''}>${esc(c)}</option>`).join('')}</select></label></div>
   <p class="small mut" style="margin:0 0 4px">Predictors</p><div class="btns" style="margin-bottom:10px">${numC.filter(c => c !== s.y).map(c => `<label class="chk small" style="padding:2px 8px;border:1px solid var(--line);border-radius:6px"><input type="checkbox" data-x="${esc(c)}"${s.xs.includes(c) ? ' checked' : ''}><span>${esc(c)}</span></label>`).join('')}</div><div data-res></div></div>`;
  const rerun = () => M.regression(out, ds, rows, numC);
  $('[data-k]', out).onchange = e => { s.kind = e.target.value; rerun(); }; $('[data-y]', out).onchange = e => { s.y = e.target.value; rerun(); };
  $$('[data-x]', out).forEach(c => c.onchange = () => { s.xs = c.checked ? [...s.xs, c.dataset.x] : s.xs.filter(x => x !== c.dataset.x); rerun(); });
  const res = $('[data-res]', out);
  try {
    if (!s.xs.length) throw new Error('Choose at least one predictor.');
    const yi = ds.columns.indexOf(s.y), xi = s.xs.map(c => ds.columns.indexOf(c));
    const data = rows.map(r => [SS.num(r[yi]), ...xi.map(j => SS.num(r[j]))]).filter(r => r.every(isFinite));
    if (data.length < s.xs.length + 5) throw new Error('Too few complete rows (' + data.length + ') for this many predictors.');
    const y = data.map(r => r[0]), X = data.map(r => [1, ...r.slice(1)]);
    if (s.kind === 'logit' && y.some(v => v !== 0 && v !== 1)) throw new Error('Logistic regression needs an outcome coded 0 and 1.');
    const m = s.kind === 'ols' ? SS.ols(X, y) : SS.logit(X, y);
    const names = ['(Intercept)', ...s.xs];
    res.innerHTML = `${ds.origin === 'Simulated demonstration data' ? '<p class="notice">Simulated data: these estimates recover the generator’s built-in relationships. They are not findings.</p>' : ''}
     <div class="tablewrap"><table class="data"><thead><tr><th>Term</th><th class="num">Estimate</th><th class="num">Std. error</th><th class="num">${s.kind === 'ols' ? 't' : 'z'}</th><th class="num">p (approx.)</th>${s.kind === 'logit' ? '<th class="num">Odds ratio</th>' : ''}</tr></thead><tbody>${names.map((nm, i) => `<tr><td>${esc(nm)}</td><td class="num">${m.b[i].toFixed(4)}</td><td class="num">${m.se[i].toFixed(4)}</td><td class="num">${m.z[i].toFixed(2)}</td><td class="num">${m.p[i] < .001 ? '<0.001' : m.p[i].toFixed(3)}</td>${s.kind === 'logit' ? `<td class="num">${Math.exp(m.b[i]).toFixed(3)}</td>` : ''}</tr>`).join('')}</tbody></table></div>
     <p class="small" style="margin-top:8px">n = ${m.n}. ${s.kind === 'ols' ? `R² = ${m.r2.toFixed(3)}, adjusted R² = ${m.adj.toFixed(3)}.` : `McFadden pseudo-R² = ${m.pseudo.toFixed(3)}. In-sample Brier = ${(m.fitted.reduce((a, p, t) => a + (p - y[t]) ** 2, 0) / m.n).toFixed(3)} (in-sample scores flatter the model).`}</p>
     <p class="tiny dim">Assumptions: independent observations, correct functional form${s.kind === 'ols' ? ', constant error variance' : ''}. p-values use a normal approximation. Panel data (repeated countries or years) usually need clustered standard errors or fixed effects: fit the final model in Python with statsmodels.</p>`;
  } catch (e) { res.innerHTML = `<p class="ferr">${esc(e.message)}</p>`; }
};

/* Excel import (SheetJS loaded on demand from cdnjs) */
M.loadXLSX = () => window.XLSX ? Promise.resolve(window.XLSX) : new Promise((res, rej) => { const s = document.createElement('script'); s.src = 'https://cdnjs.cloudflare.com/ajax/libs/xlsx/0.18.5/xlsx.full.min.js'; s.onload = () => res(window.XLSX); s.onerror = () => rej(new Error('Could not load the Excel reader. Save the sheet as CSV and import that instead.')); document.head.appendChild(s); });
M.excelToRows = async file => {
  const X = await M.loadXLSX(); const buf = await file.arrayBuffer(); const wb = X.read(buf, { type: 'array', cellDates: true });
  const pick = wb.SheetNames.length > 1 ? await new Promise(res => { const b = document.createElement('div'); b.innerHTML = `<label class="f">Sheet<select id="f_sheet">${wb.SheetNames.map(n => `<option>${esc(n)}</option>`).join('')}</select></label>`; const d = UI.dialog({ title: 'Choose a sheet', body: b, onClose: () => res(null) }); $('.df', d).innerHTML = '<span></span><button class="pri">Use this sheet</button>'; $('.df button', d).onclick = () => { const v = $('#f_sheet', b).value; d.close(); res(v); }; }) : wb.SheetNames[0];
  if (!pick) return null;
  const rows = X.utils.sheet_to_json(wb.Sheets[pick], { header: 1, raw: false, defval: '' });
  return rows.filter(r => r.some(v => String(v).trim() !== '')).map(r => r.map(v => String(v)));
};

/* ---------- feature status ---------- */
M.status = root => {
  const F = [
    ['Fully functional', 'b-ver', ['Saving, editing, deleting, searching, sorting and filtering in every module', 'CSV and JSON import and export for every record type; full JSON backup and restore (merge or replace)', 'Global geography: 250 countries and territories, 9 macro-regions and their subregions, organisations', 'Interactive world map: pan, zoom, search, colour by events, watch level, risk or your indicators; relationship lines; event pins from source coordinates', 'Global intelligence centre with regional and thematic filters', 'Country and organisation profiles with sources, evidence quality and review date; nine-point analytical brief', 'Actors and relationships, separating documented relationships from interpretations', 'Events classified as verified, assessment, forecast or unverified, with validation', 'Early-warning indicators, scenarios with probability checks, risk assessments and risk matrix', 'Research projects, questions, hypotheses, literature reviews, frameworks, methodology, gaps, notes and timeline', 'Academic library with Harvard references, missing-detail flags, verification status and reference lists', 'Theory laboratory: 12 frameworks, side-by-side comparison, applications and case comparison', 'Datasets from CSV or Excel, table view, column summaries, scatter, line, correlation matrix, OLS and logistic regression', 'Forecasting targets, Brier score, calibration chart, Murphy decomposition, model validation records', 'Writing studio with templates, autosave, references from your library, automatic and manual quality checks, Markdown export', 'Progress tracking across assignments, dissertation, Python, methods, reading, postgraduate preparation and portfolio', 'Version 2.0 Early Warning Centre: global 30, 90 and 180-day conflict probabilities from the lab\'s own validated model, country profiles, alerts, forecast evaluation and data-source monitoring. It shows what the data pipeline last published; it never computes or invents forecasts in the browser']],
    ['Works only inside Claude', 'b-fc', ['AI research assistant: uses Claude through the app’s built-in connection when you open the app in Claude. Elsewhere it says it is unavailable and never simulates answers.', 'Saving to private cloud storage across devices: inside Claude. When run locally on your computer, records are saved in that browser and you should back up regularly.']],
    ['Demonstration only', 'b-demo', ['Illustrative example records (fictional places, marked “Illustrative”, removable in one step)', 'Simulated demo dataset (marked as simulated everywhere it appears)']],
    ['Requires external integration', 'b-ass', ['Live data from ACLED, UCDP, V-Dem, World Bank or UN: import exported files for now', 'OpenAI or direct Claude API access with your own keys: needs a secure backend', 'Live news monitoring']],
    ['Planned for a future version', '', ['Next.js, TypeScript and Tailwind front end with Supabase/PostgreSQL and authentication', 'Python analytical service (fixed effects, clustered errors, machine learning, cross-validation)', 'Finer map boundaries and sub-national layers', 'PDF text extraction for the AI assistant', 'Collaboration and sharing controls']]
  ];
  root.innerHTML = `<div class="phead"><div><h1>Feature status</h1><p>What works now, what is demonstration only, what needs an outside integration, and what is planned.</p></div></div>${F.map(([h, c, L]) => `<div class="panel" style="margin-bottom:14px"><h3>${tag(h, c)}</h3><ul class="small" style="margin:0;padding-left:20px">${L.map(x => `<li style="margin:4px 0">${esc(x)}</li>`).join('')}</ul></div>`).join('')}
   <div class="panel"><h3>Known limitations</h3><ul class="small" style="margin:0;padding-left:20px"><li>Each record is limited to about 256 KB, and the app holds up to 25,000 records in Claude’s storage. Very large datasets belong in Python.</li><li>The map uses 1:110m boundaries, so very small states are found by search rather than clicking.</li><li>Regression p-values use a normal approximation and assume independent observations.</li><li>Excel files are read with SheetJS 0.18.5; open only spreadsheets you trust.</li><li>Teaching notes in the theory lab are summaries, not substitutes for the key works.</li></ul></div>`;
};
})();
