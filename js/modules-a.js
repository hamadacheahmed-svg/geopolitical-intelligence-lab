/* Research OS — modules 1–4: dashboard, research management, geopolitical intelligence, academic library */
(() => {
const { esc, $, $$, fmtD, daysUntil, fmtDT } = RO.u;
const st = RO.store, UI = RO.ui, tag = RO.tagHTML;
const M = RO.modules = RO.modules || {};

/* shared: tabbed page with entity views */
M.tabbed = (root, { title, intro, tabs, key }) => {
  const cur = (M._tab ||= {})[key] ||= tabs[0].id;
  root.innerHTML = `<div class="phead"><div><h1>${esc(title)}</h1>${intro ? `<p>${intro}</p>` : ''}</div></div>
   <div class="tabs" role="tablist">${tabs.map(t => `<button role="tab" aria-selected="${t.id === cur}" data-t="${t.id}">${esc(t.label)}</button>`).join('')}</div><div data-tab></div>`;
  const host = $('[data-tab]', root);
  const show = id => { M._tab[key] = id; $$('[data-t]', root).forEach(b => b.setAttribute('aria-selected', b.dataset.t === id)); const t = tabs.find(x => x.id === id); host.innerHTML = ''; M._view = t.render(host) || null; };
  $$('[data-t]', root).forEach(b => b.onclick = () => show(b.dataset.t));
  show(cur);
};

/* ---------- deadlines aggregated across modules ---------- */
M.deadlines = () => {
  const out = [];
  st.list('projects').forEach(p => p.due && p.status !== 'Complete' && out.push({ d: p.due, what: p.title, kind: 'Project deadline', go: 'research' }));
  st.list('timeline').forEach(t => !t.done && out.push({ d: t.date, what: t.title, kind: 'Milestone', go: 'research' }));
  st.list('goals').forEach(g => g.due && g.status !== 'Done' && g.status !== 'Dropped' && out.push({ d: g.due, what: g.title, kind: g.area, go: 'progress' }));
  st.list('documents').forEach(w => w.due && w.status !== 'Submitted' && out.push({ d: w.due, what: w.title, kind: w.kind, go: 'writing' }));
  st.list('targets').forEach(t => t.status === 'Open' && out.push({ d: t.resolveBy, what: t.question, kind: 'Forecast resolves', go: 'forecast' }));
  return out.filter(x => x.d).sort((a, b) => a.d.localeCompare(b.d));
};
const due = d => { const n = daysUntil(d); return n < 0 ? tag(-n + ' days overdue', 'b-unv') : n === 0 ? tag('Today', 'b-hi') : n <= 7 ? tag('In ' + n + ' day' + (n > 1 ? 's' : ''), 'b-ass') : `<span class="tiny mut">${esc(fmtD(d))}</span>`; };

/* ---------- MODULE 1: dashboard ---------- */
M.dashboard = root => {
  const P = st.list('projects'), act = P.filter(p => p.status === 'Active' || p.status === 'Writing up');
  const D = M.deadlines().filter(x => daysUntil(x.d) <= 30);
  const src = st.list('sources'), ver = src.filter(s => s.verify?.startsWith('Verified')).length;
  const tg = st.list('targets'), res = tg.filter(t => t.status === 'Resolved yes' || t.status === 'Resolved no');
  const B = RO.stats.brier(res.map(t => ({ p: t.prob / 100, o: t.status === 'Resolved yes' ? 1 : 0 })));
  const G = st.list('goals'), gDone = G.filter(g => g.status === 'Done').length;
  const pr = st.list('priorities').filter(p => p.active).sort((a, b) => a.rank - b.rank);
  const acts = (st.get('meta', 'activity')?.items || []).slice(0, 10);
  const recentSrc = src.slice().sort((a, b) => (b.created || '').localeCompare(a.created || '')).slice(0, 6);
  const empty = !P.length && !src.length && !tg.length && !G.length;
  const hasDemo = st.COLLS.some(c => st.list(c).some(r => r.demo));
  const area = {}; G.forEach(g => { (area[g.area] ||= []).push(+g.progress || 0); });
  root.innerHTML = `<div class="phead"><div><h1>Dashboard</h1><p>${esc(new Date().toLocaleDateString('en-GB', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' }))}</p></div>
   <div class="btns"><a href="#research"><button>New project</button></a><a href="#library"><button>Add source</button></a><a href="#forecast"><button class="pri">New forecast</button></a></div></div>
   ${empty ? `<div class="notice info"><b>Welcome.</b> Everything starts empty, and nothing here is live news. Add your own projects, sources and forecasts, or load a small set of illustrative examples (all clearly marked and removable in one step) to see how the modules fit together. <div class="btns" style="margin-top:10px"><button class="pri" data-demo>Load illustrative examples</button></div></div>` : ''}
   ${hasDemo ? `<div class="notice">Illustrative example records are loaded. They are marked <span class="tag b-demo">Illustrative</span> and are not real data. <a href="#data">Remove them</a> when you no longer need them.</div>` : ''}
   <div class="kpis">
    <div class="kpi"><b>${act.length}</b><span>active projects</span></div>
    <div class="kpi"><b>${D.length}</b><span>deadlines in next 30 days</span></div>
    <div class="kpi"><b>${src.length}</b><span>sources, ${ver} verified</span></div>
    <div class="kpi"><b>${tg.filter(t => t.status === 'Open').length}</b><span>open forecasts</span></div>
    <div class="kpi"><b>${B ? B.bs.toFixed(3) : '–'}</b><span>${B ? 'mean Brier, ' + B.n + ' resolved' : 'Brier score: none resolved'}</span></div>
    <div class="kpi"><b>${G.length ? Math.round(gDone / G.length * 100) + '%' : '–'}</b><span>development goals done</span></div>
   </div>
   <div class="grid g3">
    <div class="panel"><h3>Upcoming deadlines <a class="tiny" href="#progress">All</a></h3>${D.length ? `<ul class="list">${D.slice(0, 8).map(x => `<li><span><a href="#${x.go}">${esc(x.what)}</a><br><span class="tiny dim">${esc(x.kind)}</span></span>${due(x.d)}</li>`).join('')}</ul>` : '<p class="mut small">Nothing due in the next 30 days.</p>'}</div>
    <div class="panel"><h3>Active research projects <a class="tiny" href="#research">Manage</a></h3>${act.length ? `<ul class="list">${act.sort((a, b) => (a.due || '9').localeCompare(b.due || '9')).slice(0, 6).map(p => `<li style="display:block"><div style="display:flex;justify-content:space-between;gap:8px"><b>${esc(p.title)}</b>${p.priority === 'High' ? tag('High', 'b-hi') : ''}</div>${RO.progHTML(p.progress)}</li>`).join('')}</ul>` : '<p class="mut small">No active projects.</p>'}</div>
    <div class="panel"><h3>Current priorities <button class="link" data-addpri>Add</button></h3>${pr.length ? `<ol style="margin:0;padding-left:20px">${pr.map(p => `<li style="padding:5px 0"><a href="#" data-pri="${esc(p.id)}">${esc(p.title)}</a>${p.notes ? `<br><span class="tiny dim">${esc(p.notes)}</span>` : ''}</li>`).join('')}</ol>` : '<p class="mut small">Set two or three priorities for this term.</p>'}</div>
    <div class="panel"><h3>Recent activity</h3>${acts.length ? `<ul class="list">${acts.map(a => `<li><span class="small">${a.coll === 'meta' || a.coll === 'aisaves' ? esc(a.what) + ': ' + esc(a.label) : esc(a.what) + ' ' + esc((RO.schemas[a.coll]?.one || a.coll).toLowerCase()) + ': ' + esc(a.label)}</span><span class="tiny dim" style="white-space:nowrap">${esc(fmtDT(a.t))}</span></li>`).join('')}</ul>` : '<p class="mut small">Your changes will appear here.</p>'}</div>
    <div class="panel"><h3>Recently saved sources <a class="tiny" href="#library">Library</a></h3>${recentSrc.length ? `<ul class="list">${recentSrc.map(s => `<li><span class="small">${esc(RO.harvard.authorsShort(s) || 'No author')} (${esc(s.year || 'n.d.')}) ${esc(s.title)}</span>${s.verify?.startsWith('Verified') ? tag('Verified', 'b-ver') : tag('Unverified', 'b-ass')}</li>`).join('')}</ul>` : '<p class="mut small">No sources yet.</p>'}</div>
    <div class="panel"><h3>Progress by area <a class="tiny" href="#progress">Details</a></h3>${Object.keys(area).length ? RO.chart.bars(Object.entries(area).map(([k, v]) => ({ label: k, v: Math.round(v.reduce((a, b) => a + b, 0) / v.length) })), 100, v => v + '%') : '<p class="mut small">Add goals in Progress to see this.</p>'}</div>
   </div>`;
  $('[data-demo]', root)?.addEventListener('click', e => { e.target.disabled = true; RO.demo.load().then(n => UI.toast(n + ' illustrative records added.', 'ok')).catch(err => UI.toast(err.message, 'err')); });
  $('[data-addpri]', root).onclick = () => UI.editRecord('priorities', null, { preset: { rank: pr.length + 1, active: true } });
  root.addEventListener('click', e => { const a = e.target.closest('[data-pri]'); if (a) { e.preventDefault(); UI.editRecord('priorities', st.get('priorities', a.dataset.pri)); } });
};

/* ---------- MODULE 2: research management ---------- */
const notesTab = (kind, label) => ({ id: kind, label, render: h => UI.entityView(h, { coll: 'notes', key: 'notes-' + kind, preset: { kind } }) });
M.research = root => M.tabbed(root, { key: 'research', title: 'Research management', intro: 'Projects, questions, hypotheses, literature, frameworks, gaps and timeline. Link each entry to a project so the timeline and dashboard stay connected.',
  tabs: [
    { id: 'projects', label: 'Projects', render: h => UI.entityView(h, { coll: 'projects', open: p => M.projectDetail(p) }) },
    notesTab('Research question', 'Questions'), notesTab('Hypothesis', 'Hypotheses'), notesTab('Literature review', 'Literature review'),
    notesTab('Theoretical framework', 'Frameworks'), notesTab('Research gap', 'Gaps'), notesTab('Note', 'Notes'),
    { id: 'timeline', label: 'Timeline', render: h => M.timelineView(h) }] });

M.projectDetail = p => {
  const notes = st.list('notes').filter(n => n.project === p.id), tl = st.list('timeline').filter(t => t.project === p.id).sort((a, b) => a.date.localeCompare(b.date));
  const docs = st.list('documents').filter(d => d.project === p.id);
  const by = k => notes.filter(n => n.kind === k);
  const body = `${p.demo ? '<p class="notice">Illustrative example, not real data.</p>' : ''}
   <div class="btns" style="margin-bottom:10px">${tag(p.status)} ${p.priority === 'High' ? tag('High priority', 'b-hi') : tag(p.priority + ' priority')} ${p.due ? tag('Due ' + fmtD(p.due)) : ''}</div>
   ${RO.progHTML(p.progress)}
   ${p.question ? `<h4 style="margin-top:14px">Research question</h4><p>${esc(p.question)}</p>` : ''}${p.summary ? `<h4>Aims and scope</h4><p>${esc(p.summary)}</p>` : ''}
   ${['Research question', 'Hypothesis', 'Literature review', 'Theoretical framework', 'Research gap', 'Note'].map(k => by(k).length ? `<h4 style="margin-top:12px">${esc(k)}s (${by(k).length})</h4><ul>${by(k).map(n => `<li>${esc(n.title)}${n.status ? ' <span class="tiny dim">' + esc(n.status) + '</span>' : ''}</li>`).join('')}</ul>` : '').join('')}
   <h4 style="margin-top:12px">Timeline</h4>${tl.length ? `<ul>${tl.map(t => `<li>${esc(fmtD(t.date))}: ${esc(t.title)} ${t.done ? tag('Done', 'b-ver') : ''}</li>`).join('')}</ul>` : '<p class="mut small">No milestones.</p>'}
   ${docs.length ? `<h4>Writing</h4><ul>${docs.map(d => `<li>${esc(d.title)} (${esc(d.kind)})</li>`).join('')}</ul>` : ''}`;
  const d = UI.dialog({ title: p.title, body, wide: true });
  $('.df', d).innerHTML = '<div class="btns"><button data-n>Add entry</button><button data-m>Add milestone</button></div><button class="pri" data-e>Edit project</button>';
  $('[data-e]', d).onclick = () => { d.close(); UI.editRecord('projects', p); };
  $('[data-n]', d).onclick = () => { d.close(); UI.editRecord('notes', null, { preset: { project: p.id } }); };
  $('[data-m]', d).onclick = () => { d.close(); UI.editRecord('timeline', null, { preset: { project: p.id } }); };
};
M.timelineView = h => {
  h.innerHTML = '<div data-list></div><h3 style="margin:20px 0 10px">Visual timeline</h3><div data-vis></div>';
  const v = UI.entityView($('[data-list]', h), { coll: 'timeline' });
  const T = st.list('timeline').sort((a, b) => a.date.localeCompare(b.date));
  const vis = $('[data-vis]', h);
  if (!T.length) { vis.innerHTML = ''; return v; }
  const t0 = T[0].date, span = Math.max(1, daysUntil(T[T.length - 1].date) - daysUntil(t0));
  const todayPos = Math.max(0, Math.min(100, (-daysUntil(t0)) / span * 100));
  vis.innerHTML = `<div class="panel"><div style="position:relative;border-left:2px solid var(--line2);margin-left:8px;padding-left:18px">${T.map(t => `<div style="position:relative;padding:6px 0"><span style="position:absolute;left:-25px;top:12px;width:12px;height:12px;border-radius:50%;background:${t.done ? 'var(--ok)' : daysUntil(t.date) < 0 ? 'var(--bad)' : 'var(--acc)'}"></span><b class="small">${esc(fmtD(t.date))}</b> ${esc(t.title)} <span class="tiny dim">${esc(RO.store.get('projects', t.project)?.title || '')}</span></div>`).join('')}</div><p class="tiny dim" style="margin-top:8px">Blue: upcoming. Green: done. Red: overdue. Today is ${Math.round(todayPos)}% of the way through this timeline.</p></div>`;
  return v;
};

/* ---------- MODULE 3: geopolitical intelligence ---------- */
M.intel = root => M.tabbed(root, { key: 'intel', title: 'Intelligence workspace', intro: 'An analytical workspace. It holds only what you enter: no live news feed is connected, and nothing is filled in automatically. Every event carries a classification so facts, assessments and forecasts stay separate.',
  tabs: [
    { id: 'events', label: 'Events and assessments', render: h => { h.innerHTML = `<div class="legend">${RO.CLASS.map(c => RO.classTag(c)).join('')}<span>Verified events need a named source; forecasts need a probability.</span></div><div></div>`; return UI.entityView(h.lastElementChild, { coll: 'events' }); } },
    { id: 'countries', label: 'Profiles', render: h => { h.innerHTML = '<div class="btns" style="margin-bottom:10px"><button data-w>Add from world list</button><a href="#map"><button>Open map</button></a></div><div></div>'; $('[data-w]', h).onclick = () => M.addFromWorld(); return UI.entityView(h.lastElementChild, { coll: 'countries', open: c => M.countryBrief(c) }); } },
    { id: 'actors', label: 'Political actors', render: h => UI.entityView(h, { coll: 'actors' }) },
    { id: 'relations', label: 'Relationships', render: h => UI.entityView(h, { coll: 'relations' }) },
    { id: 'risks', label: 'Risk assessments', render: h => M.risks(h) },
    { id: 'indicators', label: 'Indicators', render: h => UI.entityView(h, { coll: 'indicators' }) },
    { id: 'ew', label: 'Early warning', render: h => M.earlyWarning(h) },
    { id: 'history', label: 'Historical events', render: h => UI.entityView(h, { coll: 'events', key: 'hist', preset: { type: 'Historical' } }) },
    { id: 'scen', label: 'Scenarios', render: h => M.scenarios(h) }] });

M.countryBrief = c => {
  const ev = st.list('events').filter(e => e.country === c.id).sort((a, b) => b.date.localeCompare(a.date));
  const ac = st.list('actors').filter(a => a.country === c.id), ind = st.list('indicators').filter(i => i.country === c.id), sc = st.list('scenarios').filter(s => s.country === c.id);
  const rel = st.list('relations').filter(r => RO.partyCountry(r.a)?.id === c.id || RO.partyCountry(r.b)?.id === c.id);
  const sec = (t, x) => x ? `<h4 style="margin-top:14px">${t}</h4>${x}` : '';
  const body = `${c.demo ? '<p class="notice">Illustrative example about a fictional place. Not real data.</p>' : ''}
   <p class="small mut">A brief built from your records, in the order of the project’s nine-point analysis frame. Empty headings show gaps in your coverage.</p>
   <p class="small">${esc([RO.regionOf(c).region, RO.regionOf(c).sub].filter(Boolean).join(' › '))} ${c.iso ? '· ' + esc(c.iso) : ''} · ${tag((c.evq || 'Evidence not yet assessed').split(':')[0])} ${c.reviewed ? '· reviewed ' + esc(fmtD(c.reviewed)) : ''}</p>
   ${[['Political system and institutions', c.system], ['Political leadership and government', c.leadership], ['Economic structure', c.economy], ['Foreign policy', c.foreign], ['Military and security context', c.military], ['Strategic resources', c.resources], ['Social and demographic indicators', c.social], ['Geopolitical risks and uncertainties', c.risks]].map(([t, v]) => sec(t, v ? `<p style="white-space:pre-wrap">${esc(v)}</p>` : '<p class="miss small">Gap.</p>')).join('')}
   ${c.orgs?.length ? sec('Regional and international organisations', '<p>' + c.orgs.map(o => tag(o)).join('') + '</p>') : ''}
   ${sec('1. Historical background', ev.filter(e => e.type === 'Historical').map(e => `<p>${RO.classTag(e.cls)} ${esc(fmtD(e.date))}: ${esc(e.title)}</p>`).join('') || (c.summary ? `<p>${esc(c.summary)}</p>` : '<p class="miss small">Gap: no historical background recorded.</p>'))}
   ${sec('2. Main political actors', ac.length ? `<ul>${ac.map(a => `<li><b>${esc(a.name)}</b> (${esc(a.type)})${a.interests ? ': ' + esc(a.interests) : ''}</li>`).join('')}</ul>` : '<p class="miss small">Gap: no actors recorded.</p>')}
   ${sec('3. Economic and institutional factors', ind.filter(i => i.kind === 'Economic' || i.kind === 'Political').map(i => `<p>${esc(i.name)}: ${i.value !== '' && i.value != null ? esc(i.value + ' ' + (i.unit || '') + ' (' + (i.period || 'period?') + '; ' + (i.source || 'no source') + ')') : '<span class="dim">no value</span>'}</p>`).join('') || '<p class="miss small">Gap: no economic or institutional indicators.</p>')}
   ${sec('4. Strategic interests', c.interests ? `<p>${esc(c.interests)}</p>` : '<p class="miss small">Gap.</p>')}
   ${sec('5. Domestic political dynamics', c.domestic ? `<p>${esc(c.domestic)}</p>` : '<p class="miss small">Gap.</p>')}
   ${sec('6. Regional and international influences', rel.length ? `<ul>${rel.map(r => `<li>${esc(RO.schemas.relations.title(r))}: ${esc(r.domain)}, ${esc(r.state)}${r.trend ? ', ' + esc(r.trend) : ''} ${r.basis === 'Documented relationship' ? tag('Documented', 'b-ver') : tag('Interpretation', 'b-ass')}</li>`).join('')}</ul>` : '<p class="miss small">Gap: no relations recorded.</p>')}
   ${sec('7. Alternative scenarios', sc.length ? `<ul>${sc.map(s => `<li>${esc(s.title)}: <b>${esc(s.prob)}%</b> (${esc(s.confidence || 'confidence not stated')})</li>`).join('')}</ul>` : '<p class="miss small">Gap: no scenarios.</p>')}
   ${sec('8. Early-warning indicators', ind.filter(i => i.kind === 'Early warning').map(i => `<p>${esc(i.name)}: ${esc(i.status || 'status not set')}</p>`).join('') || '<p class="miss small">Gap: no early-warning indicators.</p>')}
   ${sec('Sources used', c.sources ? `<p class="small" style="white-space:pre-wrap">${esc(c.sources)}</p>` : '<p class="miss small">No sources recorded for this profile.</p>')}
   ${sec('9. Recent events and assessments', ev.filter(e => e.type !== 'Historical').slice(0, 10).map(e => `<p>${RO.classTag(e.cls)} ${esc(fmtD(e.date))}: ${esc(e.title)}${e.against ? `<br><span class="tiny dim">Against: ${esc(e.against)}</span>` : ''}</p>`).join('') || '<p class="miss small">No events recorded.</p>')}`;
  const d = UI.dialog({ title: c.name + ': analytical brief', body, wide: true });
  $('.df', d).innerHTML = '<span></span><button class="pri">Edit profile</button>';
  $('.df button', d).onclick = () => { d.close(); UI.editRecord('countries', c); };
};

M.earlyWarning = h => {
  const C = st.list('countries'), I = st.list('indicators').filter(i => i.kind === 'Early warning');
  const groups = [...C.map(c => ({ c, items: I.filter(i => i.country === c.id) })), { c: null, items: I.filter(i => !i.country || !st.get('countries', i.country)) }].filter(g => g.items.length);
  const cyc = ['Not observed', 'Watching', 'Observed'];
  h.innerHTML = `<div class="notice info">Early-warning indicators are tracked per country. A count of observed indicators is a prompt for analysis, not a probability: indicators here are not weighted or validated. Press a status to cycle it.</div>
   <div class="btns" style="margin-bottom:12px"><button class="pri" data-new>New early-warning indicator</button><button data-starter>Add a starter checklist to a country</button></div>
   ${groups.length ? `<div class="cards">${groups.map(g => { const o = g.items.filter(i => i.status === 'Observed').length, w = g.items.filter(i => i.status === 'Watching').length; return `<div class="card"><h4>${esc(g.c ? g.c.name : 'No country')}</h4><p class="small"><b style="color:var(--bad)">${o}</b> observed · <b style="color:var(--warn)">${w}</b> watching · ${g.items.length} tracked</p>${g.items.map(i => `<div style="display:flex;justify-content:space-between;gap:8px;align-items:center;padding:5px 0;border-top:1px solid var(--line)"><a href="#" class="small" data-ed="${esc(i.id)}">${esc(i.name)}</a><button class="${i.status === 'Observed' ? 'danger armed' : ''}" style="min-width:110px" data-cy="${esc(i.id)}">${esc(i.status || 'Not observed')}</button></div>`).join('')}</div>`; }).join('')}</div>` : '<div class="empty">No early-warning indicators yet. Add your own, or a starter checklist for a country you have profiled.</div>'}`;
  $('[data-new]', h).onclick = () => UI.editRecord('indicators', null, { preset: { kind: 'Early warning', status: 'Not observed' } });
  $('[data-starter]', h).onclick = () => {
    if (!C.length) { UI.toast('Add a country or region first.', 'err'); return; }
    const b = document.createElement('div');
    b.innerHTML = `<p class="small mut">Adds 12 generic escalation indicators that I assembled as a starting point. They are not drawn from one validated model: adapt or delete them, and record evidence for each.</p><label class="f">Country or region<select id="f_sc">${C.map(c => `<option value="${esc(c.id)}">${esc(c.name)}</option>`).join('')}</select></label>`;
    const d = UI.dialog({ title: 'Starter early-warning checklist', body: b });
    $('.df', d).innerHTML = '<span></span><button class="pri">Add 12 indicators</button>';
    $('.df button', d).onclick = async () => { const cid = $('#f_sc', b).value; $('.df button', d).disabled = true; try { for (const [n, s] of RO.demo.EW) await st.put('indicators', { name: n, kind: 'Early warning', country: cid, status: 'Not observed', source: '', notes: 'Where to look: ' + s }, { silent: true }); st.log('Created', 'indicators', '12 starter early-warning indicators'); UI.toast('Starter checklist added.', 'ok'); d.close(); } catch (e) { UI.toast(e.message, 'err'); } };
  };
  h.addEventListener('click', async e => {
    const c = e.target.closest('[data-cy]'), ed = e.target.closest('[data-ed]');
    if (ed) { e.preventDefault(); UI.editRecord('indicators', st.get('indicators', ed.dataset.ed)); }
    if (c) { const r = { ...st.get('indicators', c.dataset.cy) }; r.status = cyc[(cyc.indexOf(r.status || 'Not observed') + 1) % 3]; try { await st.put('indicators', r); } catch (er) { UI.toast(er.message, 'err'); } }
  });
};

M.scenarios = h => {
  h.innerHTML = '<div data-cmp></div><h3 style="margin:20px 0 10px">All scenarios</h3><div data-list></div>';
  const S = st.list('scenarios'); const sets = {}; S.forEach(s => (sets[s.set || 'Unassigned'] ||= []).push(s));
  $('[data-cmp]', h).innerHTML = Object.keys(sets).length ? `<h3 style="margin-bottom:10px">Compare scenario sets</h3><div class="grid g2">${Object.entries(sets).map(([k, a]) => { const sum = a.reduce((s, x) => s + (+x.prob || 0), 0); return `<div class="panel"><h3>${esc(k)}</h3>${RO.chart.bars(a.sort((x, y) => y.prob - x.prob).map(s => ({ label: s.title, v: +s.prob || 0 })), 100, v => v + '%')}<p class="tiny ${Math.abs(sum - 100) > 5 ? 'ferr' : 'dim'}" style="margin-top:8px">Total ${sum}%${Math.abs(sum - 100) > 5 ? ': if these are mutually exclusive outcomes they should add up to about 100%.' : '.'}</p>${a.map(s => s.signposts ? `<p class="tiny"><b>${esc(s.title)} signposts:</b> ${esc(s.signposts)}</p>` : '').join('')}</div>`; }).join('')}</div>` : '';
  return UI.entityView($('[data-list]', h), { coll: 'scenarios' });
};

/* ---------- MODULE 4: academic library ---------- */
M.library = root => M.tabbed(root, { key: 'library', title: 'Academic library', intro: 'Store sources with full bibliographic details and generate Harvard references (Cite Them Right style). The app never fills in bibliographic details for you: missing fields are flagged, not guessed.',
  tabs: [
    { id: 'all', label: 'Sources', render: h => UI.entityView(h, { coll: 'sources' }) },
    { id: 'refs', label: 'Reference list', render: h => M.refList(h) },
    { id: 'concepts', label: 'Theories and concepts', render: h => M.concepts(h) }] });
M.refList = h => {
  const S = st.list('sources'); const tags = [...new Set(S.flatMap(s => s.tags || []))].sort(); const P = st.list('projects');
  h.innerHTML = `<div class="toolbar"><label class="f"><span>Include</span><select data-sel><option value="all">All sources</option><option value="verified">Verified sources only</option>${tags.map(t => `<option value="t:${esc(t)}">Tag: ${esc(t)}</option>`).join('')}${P.map(p => `<option value="p:${esc(p.id)}">Cited in notes of: ${esc(p.title)}</option>`).join('')}</select></label><button data-copy>Copy list</button><button data-dl>Download .txt</button></div><div data-out class="panel"></div>`;
  const pick = () => { const v = $('[data-sel]', h).value; let L = S; if (v === 'verified') L = S.filter(s => s.verify?.startsWith('Verified')); else if (v.startsWith('t:')) L = S.filter(s => (s.tags || []).includes(v.slice(2))); else if (v.startsWith('p:')) { const ids = new Set(st.list('notes').filter(n => n.project === v.slice(2)).map(n => n.source)); L = S.filter(s => ids.has(s.id)); } return L.sort((a, b) => RO.harvard.sortKey(a).localeCompare(RO.harvard.sortKey(b))); };
  const draw = () => { const L = pick(); const R = L.map(RO.harvard); const nMiss = R.filter(r => r.miss.length).length, nUnv = L.filter(s => !s.verify?.startsWith('Verified')).length;
    $('[data-out]', h).innerHTML = L.length ? `<h3>Reference list</h3>${(nMiss || nUnv) ? `<p class="notice">${nMiss ? nMiss + ' reference(s) have missing details (in red). ' : ''}${nUnv ? nUnv + ' source(s) are not yet verified.' : ''}</p>` : ''}${R.map((r, i) => `<div class="ref">${r.html}${!L[i].verify?.startsWith('Verified') ? ' ' + tag('Unverified', 'b-ass') : ''}</div>`).join('')}` : '<p class="mut">No sources in this selection.</p>'; };
  $('[data-sel]', h).onchange = draw; draw();
  const txt = () => 'Reference list\n\n' + pick().map(s => RO.harvard(s).text).join('\n\n');
  $('[data-copy]', h).onclick = () => UI.copy(txt()); $('[data-dl]', h).onclick = () => UI.saveFile('references-' + RO.u.today() + '.txt', txt());
};
M.concepts = h => {
  const S = st.list('sources'); const m = {}; S.forEach(s => (s.theories || []).forEach(t => (m[t] ||= []).push(s)));
  const k = Object.keys(m).sort((a, b) => m[b].length - m[a].length);
  h.innerHTML = k.length ? `<p class="small mut">Theories and concepts you have tagged, with the sources that use them. Useful for spotting which ideas your reading over- or under-covers.</p><div class="cards">${k.map(t => `<div class="card"><h4>${esc(t)} <span class="tiny dim">${m[t].length}</span></h4>${m[t].map(s => `<p class="small" style="margin:3px 0">${esc(RO.harvard.cite(s))} ${esc(s.title)}</p>`).join('')}</div>`).join('')}</div>` : '<div class="empty">Tag sources with theories and concepts (for example “security dilemma”, “bargaining model of war”) to build this map.</div>';
};
})();
