/* Research OS — modules 5–8: forecasting lab, writing studio, AI assistant, progress; plus data and backup */
(() => {
const { esc, $, $$, fmtD, daysUntil } = RO.u;
const st = RO.store, UI = RO.ui, tag = RO.tagHTML, M = RO.modules, SS = RO.stats;

/* ---------- MODULE 5: forecasting laboratory ---------- */
M.forecast = root => M.tabbed(root, { key: 'forecast', title: 'Conflict and forecasting laboratory', intro: 'Research conflict onset, escalation, coups, insurgencies and peace processes anywhere. Define targets, import datasets, run statistics, assess risks, record models and score your forecasts. Simulated data is always labelled.',
  tabs: [
    { id: 'targets', label: 'Targets', render: h => UI.entityView(h, { coll: 'targets' }) },
    { id: 'data', label: 'Datasets', render: h => M.datasets(h) },
    { id: 'explore', label: 'Explore', render: h => M.explore(h) },
    { id: 'risks', label: 'Risk assessments', render: h => M.risks(h) },
    { id: 'models', label: 'Models and validation', render: h => M.models(h) },
    { id: 'score', label: 'Accuracy and calibration', render: h => M.scoring(h) },
    { id: 'providers', label: 'Data sources', render: h => M.providers(h) }] });

const colTypes = (cols, rows) => cols.map((c, j) => { let n = 0, num = 0; for (const r of rows.slice(0, 500)) { const v = r[j]; if (v === '' || v == null) continue; n++; if (isFinite(SS.num(v))) num++; } return n && num / n > .95 ? 'number' : 'text'; });
const originTag = ds => ds.origin === 'Simulated demonstration data' ? tag('Simulated: not real observations', 'b-demo') : tag('Imported data', 'b-ver');

M.datasets = h => {
  const D = st.list('datasets').sort((a, b) => a.name.localeCompare(b.name));
  h.innerHTML = `<div class="btns" style="margin-bottom:12px"><button class="pri" data-imp>Import CSV or Excel</button><button data-demo>Generate simulated demo dataset</button></div>
   <p class="small mut">CSV files with a header row. Large datasets are stored in chunks; very large files (over a few MB) are better analysed in Python. Data stays in this app’s private storage.</p>
   ${D.length ? `<div class="cards">${D.map(d => `<div class="card"><h4>${esc(d.name)}</h4>${originTag(d)}<p class="small mut" style="margin:6px 0">${d.nrows} rows · ${d.columns.length} columns${d.source ? ' · ' + esc(d.source) : ''}</p><div class="btns"><button data-view="${esc(d.id)}">View</button><button data-edit="${esc(d.id)}">Details</button><button data-exp="${esc(d.id)}">Export CSV</button></div></div>`).join('')}</div>` : '<div class="empty">No datasets yet. Import a CSV (for example a UCDP, ACLED or V-Dem extract you downloaded) or generate the simulated demo to practise.</div>'}
   <div data-viewer style="margin-top:18px"></div>`;
  $('[data-imp]', h).onclick = () => M.importDataset();
  $('[data-demo]', h).onclick = async e => { e.target.disabled = true; try { await M.demoDataset(); UI.toast('Simulated dataset created.', 'ok'); } catch (er) { UI.toast(er.message, 'err'); e.target.disabled = false; } };
  h.addEventListener('click', async e => {
    const b = e.target.closest('button'); if (!b) return;
    const ds = st.get('datasets', b.dataset.view || b.dataset.edit || b.dataset.exp); if (!ds) return;
    if (b.dataset.view) M.viewDataset($('[data-viewer]', h), ds);
    if (b.dataset.edit) { const d = UI.editRecord('datasets', ds); }
    if (b.dataset.exp) { const rows = await st.loadRows(ds); UI.saveFile(ds.name.replace(/\W+/g, '-') + '.csv', RO.u.toCSV(ds.columns, rows), 'text/csv'); }
  });
};
RO.schemas.datasets.onDelete = async ds => st.delRows(ds);
M.importDataset = async () => {
  const f = await UI.pickFile('.csv,text/csv,.xlsx,.xls,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,application/vnd.ms-excel'); if (!f) return;
  let rows; try { if (f.size > 20e6) throw new Error('This file is over 20 MB. Filter it in Python first, then import the extract.'); rows = /\.xlsx?$/i.test(f.name) ? await M.excelToRows(f) : RO.u.parseCSV(await UI.readFile(f)); if (!rows) return; } catch (e) { UI.toast(e.message, 'err'); return; }
  if (rows.length < 2) { UI.toast('The CSV needs a header row and at least one data row.', 'err'); return; }
  const cols = rows[0].map((c, i) => c.trim() || 'column_' + (i + 1)); const data = rows.slice(1);
  const ragged = data.filter(r => r.length !== cols.length).length;
  const b = document.createElement('div');
  b.innerHTML = `<p class="small">${data.length} rows, ${cols.length} columns: ${esc(cols.slice(0, 12).join(', '))}${cols.length > 12 ? '…' : ''}</p>${ragged ? `<p class="notice">${ragged} rows have a different number of fields from the header. They will be padded or trimmed.</p>` : ''}
   <div class="fgrid">${UI.fieldHTML(RO.schemas.datasets.fields[0], f.name.replace(/\.(csv|xlsx?)$/i, ''))}${UI.fieldHTML(RO.schemas.datasets.fields[1], 'Real data I imported')}${UI.fieldHTML(RO.schemas.datasets.fields[2])}${UI.fieldHTML(RO.schemas.datasets.fields[3])}</div>`;
  const d = UI.dialog({ title: 'Import dataset', body: b });
  $('.df', d).innerHTML = '<span></span><button class="pri">Import</button>';
  $('.df button', d).onclick = async () => {
    const rec = {}; RO.schemas.datasets.fields.forEach(x => rec[x.k] = UI.readField(x, b));
    if (!rec.name) { UI.toast('Give the dataset a name.', 'err'); return; }
    const fixed = data.map(r => { const x = r.slice(0, cols.length); while (x.length < cols.length) x.push(''); return x; });
    $('.df button', d).disabled = true; $('.df button', d).textContent = 'Saving…';
    try { await M.saveDataset({ ...rec, columns: cols }, fixed); UI.toast('Dataset imported.', 'ok'); d.close(); } catch (e) { UI.toast(e.message, 'err'); $('.df button', d).disabled = false; $('.df button', d).textContent = 'Import'; }
  };
};
M.saveDataset = async (meta, rows) => {
  const id = RO.u.uid(); meta = { ...meta, id, nrows: rows.length, types: colTypes(meta.columns, rows) };
  let chunks = 0;
  try { chunks = await st.saveRows(id, rows); }
  catch (e) { (st.rowsCache ||= {})[id] = rows; UI.toast(e.message, 'err'); }
  (st.rowsCache ||= {})[id] = rows;
  return st.put('datasets', { ...meta, chunks });
};
M.demoDataset = () => {
  const r = SS.rng(20261213), rows = [], units = ['Demo-A', 'Demo-B', 'Demo-C', 'Demo-D', 'Demo-E', 'Demo-F'];
  const gauss = () => Math.sqrt(-2 * Math.log(r() + 1e-12)) * Math.cos(2 * Math.PI * r());
  units.forEach((u, k) => { let dem = .3 + .1 * k, prev = 0;
    for (let y = 2010; y <= 2024; y++) {
      dem = Math.min(.95, Math.max(.05, dem + gauss() * .03)); const gdp = +(2 + gauss() * 2.5).toFixed(2); const prot = Math.max(0, Math.round(20 + 30 * (1 - dem) + gauss() * 10 - gdp * 2));
      const lin = -3 + 2.5 * (1 - dem) - .25 * gdp + .03 * prot + 1.2 * prev; const p = 1 / (1 + Math.exp(-lin)); const onset = r() < p ? 1 : 0;
      rows.push([u, y, gdp, prot, dem.toFixed(3), +p.toFixed(3), onset]); prev = onset;
    } });
  return M.saveDataset({ name: 'SIMULATED demo panel (not real data)', origin: 'Simulated demonstration data', source: 'Generated in the app from a known random process (seed 20261213)', notes: 'Fictional units Demo-A to Demo-F, 2010–2024. conflict_event was drawn from a logistic model of the other columns, so relationships are built in by design. model_prob is that true probability, so you can practise scoring: it should score well because it is the data-generating process. Never cite these numbers as findings.', columns: ['unit', 'year', 'gdp_growth', 'protest_events', 'democracy_index', 'model_prob', 'conflict_event'] }, rows);
};
M.viewDataset = async (host, ds) => {
  host.innerHTML = '<p class="mut">Loading rows…</p>';
  let rows; try { rows = await st.loadRows(ds); } catch (e) { host.innerHTML = `<p class="ferr">${esc(e.message)}</p>`; return; }
  const per = 50; let page = 0, sortC = -1, dir = 1, q = '';
  const types = ds.types || colTypes(ds.columns, rows);
  const summary = ds.columns.map((c, j) => { const v = rows.map(r => r[j]); const miss = v.filter(x => x === '' || x == null).length; if (types[j] !== 'number') return { c, t: 'text', miss, uniq: new Set(v).size }; const n = v.map(SS.num).filter(isFinite); return { c, t: 'number', miss, mean: SS.mean(n), sd: SS.sd(n), min: Math.min(...n), max: Math.max(...n) }; });
  const f = x => isFinite(x) ? (+x).toLocaleString('en-GB', { maximumFractionDigits: 3 }) : '–';
  const draw = () => {
    let L = rows; if (q) L = L.filter(r => r.join(' ').toLowerCase().includes(q));
    if (sortC >= 0) L = L.slice().sort((a, b) => types[sortC] === 'number' ? (SS.num(a[sortC]) - SS.num(b[sortC])) * dir : String(a[sortC]).localeCompare(String(b[sortC])) * dir);
    const pages = Math.max(1, Math.ceil(L.length / per)); page = Math.min(page, pages - 1);
    $('[data-tbl]', host).innerHTML = `<div class="tablewrap" style="max-height:520px"><table class="data"><thead><tr>${ds.columns.map((c, j) => `<th class="${types[j] === 'number' ? 'num' : ''}"><button data-sc="${j}">${esc(c)}${sortC === j ? (dir > 0 ? ' ▲' : ' ▼') : ''}</button></th>`).join('')}</tr></thead><tbody>${L.slice(page * per, page * per + per).map(r => `<tr>${r.map((v, j) => `<td class="${types[j] === 'number' ? 'num' : ''}">${esc(v)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>
     <div class="btns" style="margin-top:8px"><button data-pg="-1" ${page ? '' : 'disabled'}>Previous</button><span class="small mut">Page ${page + 1} of ${pages} · ${L.length} rows</span><button data-pg="1" ${page < pages - 1 ? '' : 'disabled'}>Next</button></div>`;
  };
  host.innerHTML = `<div class="panel"><h3>${esc(ds.name)} ${originTag(ds)}</h3>${ds.notes ? `<p class="small mut">${esc(ds.notes)}</p>` : ''}
   <h4 style="margin:10px 0 6px">Column summary</h4><div class="tablewrap"><table class="data"><thead><tr><th>Column</th><th>Type</th><th class="num">Missing</th><th class="num">Mean</th><th class="num">SD</th><th class="num">Min</th><th class="num">Max</th></tr></thead><tbody>${summary.map(s => `<tr><td>${esc(s.c)}</td><td>${s.t}</td><td class="num">${s.miss}</td>${s.t === 'number' ? `<td class="num">${f(s.mean)}</td><td class="num">${f(s.sd)}</td><td class="num">${f(s.min)}</td><td class="num">${f(s.max)}</td>` : `<td colspan="4" class="dim">${s.uniq} distinct values</td>`}</tr>`).join('')}</tbody></table></div>
   <div class="toolbar" style="margin-top:14px"><label class="f grow"><span class="sr">Search rows</span><input type="search" data-q placeholder="Search rows"></label></div><div data-tbl></div></div>`;
  $('[data-q]', host).oninput = e => { q = e.target.value.toLowerCase(); page = 0; draw(); };
  host.addEventListener('click', e => { const s = e.target.closest('[data-sc]'), p = e.target.closest('[data-pg]'); if (s) { const j = +s.dataset.sc; dir = sortC === j ? -dir : 1; sortC = j; draw(); } if (p) { page += +p.dataset.pg; draw(); } });
  draw(); host.scrollIntoView({ block: 'start' });
};

M.explore = h => {
  const D = st.list('datasets');
  if (!D.length) { h.innerHTML = '<div class="empty">Import or generate a dataset first (Datasets tab).</div>'; return; }
  const s = M._ex ||= { ds: D[0].id, kind: 'scatter', x: '', y: '', g: '' };
  if (!st.get('datasets', s.ds)) s.ds = D[0].id;
  h.innerHTML = `<div class="toolbar"><label class="f"><span>Dataset</span><select data-ds>${D.map(d => `<option value="${esc(d.id)}"${d.id === s.ds ? ' selected' : ''}>${esc(d.name)}</option>`).join('')}</select></label>
   <label class="f"><span>View</span><select data-k>${[['scatter', 'Scatter plot with fitted line'], ['line', 'Line chart over time'], ['corr', 'Correlation matrix'], ['reg', 'Regression (OLS or logistic)']].map(([v, l]) => `<option value="${v}"${s.kind === v ? ' selected' : ''}>${l}</option>`).join('')}</select></label><span data-cols style="display:contents"></span></div><div data-out></div>`;
  const out = $('[data-out]', h);
  const run = async () => {
    const ds = st.get('datasets', s.ds); out.innerHTML = '<p class="mut">Loading…</p>';
    const rows = await st.loadRows(ds); const types = ds.types || colTypes(ds.columns, rows);
    const numC = ds.columns.filter((c, j) => types[j] === 'number');
    if (!numC.includes(s.x)) s.x = numC[0] || ''; if (!numC.includes(s.y)) s.y = numC[1] || numC[0] || '';
    const sel = (k, lab, opts, blank) => `<label class="f"><span>${lab}</span><select data-c="${k}">${blank ? `<option value="">${blank}</option>` : ''}${opts.map(c => `<option${s[k] === c ? ' selected' : ''}>${esc(c)}</option>`).join('')}</select></label>`;
    if (s.kind === 'reg') { $('[data-cols]', h).innerHTML = ''; if (!numC.length) { out.innerHTML = '<div class="empty">This dataset has no numeric columns.</div>'; return; } return M.regression(out, ds, rows, numC); }
    $('[data-cols]', h).innerHTML = s.kind === 'corr' ? '' : sel('x', s.kind === 'line' ? 'Time (x)' : 'X', numC) + sel('y', 'Y', numC) + (s.kind === 'line' ? sel('g', 'Group by', ds.columns.filter((c, j) => types[j] !== 'number'), 'No grouping') : '');
    $$('[data-c]', h).forEach(e => e.onchange = () => { s[e.dataset.c] = e.value; run(); });
    const warn = ds.origin === 'Simulated demonstration data' ? '<p class="notice">Simulated data: any pattern here was built into the generator. It says nothing about the real world.</p>' : '';
    const col = c => { const j = ds.columns.indexOf(c); return rows.map(r => SS.num(r[j])); };
    if (!numC.length) { out.innerHTML = '<div class="empty">This dataset has no numeric columns.</div>'; return; }
    if (s.kind === 'scatter') {
      const x = col(s.x), y = col(s.y), fit = SS.pearson(x, y); const pts = x.map((v, i) => [v, y[i]]).filter(p => isFinite(p[0]) && isFinite(p[1]));
      out.innerHTML = `${warn}<div class="panel"><h3>${esc(s.y)} against ${esc(s.x)}</h3><p class="small">Pearson r = <b>${isFinite(fit.r) ? fit.r.toFixed(3) : '–'}</b> (n = ${fit.n}). Fitted line: ${esc(s.y)} = ${isFinite(fit.icpt) ? fit.icpt.toFixed(3) : '–'} + ${isFinite(fit.slope) ? fit.slope.toFixed(3) : '–'} × ${esc(s.x)}.</p><svg class="chart" data-svg role="img" aria-label="Scatter plot"></svg><p class="tiny dim">Correlation is not causation. Pooled panel data violate the independence assumption, so do not read a p-value into this; model it properly in Python.</p></div>`;
      RO.chart.scatter($('[data-svg]', out), pts, { xl: s.x, yl: s.y, fit });
    } else if (s.kind === 'line') {
      const x = col(s.x), y = col(s.y), gj = ds.columns.indexOf(s.g); const ser = {};
      rows.forEach((r, i) => { if (!isFinite(x[i]) || !isFinite(y[i])) return; const k = gj >= 0 ? r[gj] : s.y; (ser[k] ||= []).push([x[i], y[i]]); });
      const series = Object.entries(ser).map(([name, pts]) => { const m = {}; pts.forEach(([a, b]) => (m[a] ||= []).push(b)); return { name, pts: Object.entries(m).map(([a, b]) => [+a, SS.mean(b)]) }; });
      out.innerHTML = `${warn}<div class="panel"><h3>${esc(s.y)} over ${esc(s.x)}</h3>${series.length > 8 ? '<p class="small mut">Showing the first 8 groups.</p>' : ''}<svg class="chart" data-svg role="img" aria-label="Line chart"></svg><p class="tiny dim">Where several rows share an x value within a group, the line shows their mean.</p></div>`;
      RO.chart.line($('[data-svg]', out), series, { xl: s.x, yl: s.y });
    } else {
      const C = numC.slice(0, 15), V = C.map(col);
      const R = C.map((a, i) => C.map((b, j) => SS.pearson(V[i], V[j])));
      const bg = r => !isFinite(r) ? 'transparent' : r > 0 ? `rgba(90,169,255,${Math.abs(r) * .8})` : `rgba(255,107,122,${Math.abs(r) * .8})`;
      out.innerHTML = `${warn}<div class="panel"><h3>Correlation matrix (Pearson r, pairwise complete)</h3>${numC.length > 15 ? '<p class="small mut">First 15 numeric columns.</p>' : ''}<div class="tablewrap"><table class="data heat"><thead><tr><th></th>${C.map(c => `<th>${esc(c)}</th>`).join('')}</tr></thead><tbody>${R.map((row, i) => `<tr><th>${esc(C[i])}</th>${row.map(c => `<td style="background:${bg(c.r)}" title="n = ${c.n}">${isFinite(c.r) ? c.r.toFixed(2) : '–'}</td>`).join('')}</tr>`).join('')}</tbody></table></div><p class="tiny dim" style="margin-top:8px">Blue: positive. Red: negative. Darker: stronger. Hover a cell for n.</p></div>`;
    }
  };
  $('[data-ds]', h).onchange = e => { s.ds = e.target.value; run(); };
  $('[data-k]', h).onchange = e => { s.kind = e.target.value; run(); };
  run().catch(e => out.innerHTML = `<p class="ferr">${esc(e.message)}</p>`);
};

M.models = h => {
  h.innerHTML = '<div data-cmp></div><div data-list></div>';
  const Mo = st.list('models').filter(m => isFinite(parseFloat(m.brier)));
  if (Mo.length) {
    const rows = Mo.sort((a, b) => a.brier - b.brier).flatMap(m => [{ label: m.name, v: +m.brier }].concat(isFinite(parseFloat(m.baseline)) ? [{ label: '  baseline', v: +m.baseline, color: 'var(--dim)' }] : []));
    $('[data-cmp]', h).innerHTML = `<div class="panel" style="margin-bottom:16px"><h3>Compare models (Brier, lower is better)</h3>${RO.chart.bars(rows, Math.max(.3, ...rows.map(r => r.v)), v => v.toFixed(3))}<p class="tiny dim" style="margin-top:6px">Compare only models scored on the same test set. In-sample scores flatter a model.</p></div>`;
  }
  return UI.entityView($('[data-list]', h), { coll: 'models' });
};

M.scoring = h => {
  const T = st.list('targets'), R = T.filter(t => t.status === 'Resolved yes' || t.status === 'Resolved no');
  const B = SS.brier(R.map(t => ({ p: t.prob / 100, o: t.status === 'Resolved yes' ? 1 : 0 })));
  const demoN = R.filter(t => t.demo).length;
  h.innerHTML = `<div class="grid g2"><div class="panel"><h3>Your forecast accuracy</h3>${demoN ? `<p class="notice">${demoN} of these resolved targets are illustrative examples. Remove them before treating the score as yours.</p>` : ''}
   ${B ? `<div class="kpis" style="grid-template-columns:repeat(3,minmax(0,1fr))"><div class="kpi"><b>${B.bs.toFixed(3)}</b><span>mean Brier (n = ${B.n})</span></div><div class="kpi"><b>0.250</b><span>always 50%</span></div><div class="kpi"><b>${B.clim.toFixed(3)}</b><span>always base rate (${Math.round(B.base * 100)}%)</span></div></div>
   <p class="small">Murphy decomposition: reliability <b>${B.rel.toFixed(3)}</b> (lower is better calibrated) − resolution <b>${B.res.toFixed(3)}</b> (higher means you discriminate) + uncertainty <b>${B.unc.toFixed(3)}</b>. Brier skill against the base rate: <b>${isFinite(B.skill) ? B.skill.toFixed(2) : '–'}</b> (above 0 beats it).</p>${B.n < 30 ? `<p class="small ferr">Only ${B.n} resolved forecasts: treat these numbers as noisy.</p>` : ''}` : '<p class="mut">Resolve forecasting targets (Targets tab) to see your scores.</p>'}
   <p class="tiny dim">Brier score here is the 0–1 binary form (Brier, 1950); the decomposition uses 10 probability bins (Murphy, 1973), so it is approximate.</p></div>
   <div class="panel"><h3>Calibration</h3><svg class="chart" data-cal role="img" aria-label="Calibration chart"></svg></div></div>
   <div class="panel" style="margin-top:16px"><h3>Score predictions in a dataset</h3><p class="small mut">Validate a model: pick a dataset with a predicted-probability column (0–1) and an observed 0/1 outcome column. Use a test set the model did not see.</p><div data-ds></div></div>
   <div class="panel" style="margin-top:16px"><h3>Python equivalent</h3><div class="btns" style="margin-bottom:8px"><button data-cp>Copy code</button></div><pre data-code>import pandas as pd, numpy as np
df = pd.read_csv("predictions.csv")          # columns: p (0-1), y (0/1)
df = df.dropna(subset=["p", "y"])
brier = ((df.p - df.y) ** 2).mean()
base = df.y.mean()
print(f"Brier {brier:.3f} | base-rate baseline {base*(1-base):.3f} | n={len(df)}")
df["bin"] = pd.cut(df.p, np.linspace(0, 1, 11), include_lowest=True)
print(df.groupby("bin", observed=True).agg(n=("y", "size"), mean_p=("p", "mean"), observed=("y", "mean")))
# scikit-learn: from sklearn.metrics import brier_score_loss; brier_score_loss(df.y, df.p)</pre></div>`;
  RO.chart.calibration($('[data-cal]', h), B ? B.bins : []);
  $('[data-cp]', h).onclick = () => UI.copy($('[data-code]', h).textContent);
  const D = st.list('datasets'), box = $('[data-ds]', h);
  if (!D.length) { box.innerHTML = '<p class="small mut">No datasets yet.</p>'; return; }
  box.innerHTML = `<div class="toolbar"><label class="f"><span>Dataset</span><select data-d>${D.map(d => `<option value="${esc(d.id)}">${esc(d.name)}</option>`).join('')}</select></label><label class="f"><span>Probability column</span><select data-p></select></label><label class="f"><span>Outcome column</span><select data-o></select></label><button class="pri" data-go>Score</button></div><div data-res></div>`;
  const fill = () => { const ds = st.get('datasets', $('[data-d]', box).value); const nc = ds.columns.filter((c, j) => (ds.types || [])[j] === 'number'); $('[data-p]', box).innerHTML = nc.map(c => `<option${/prob|pred|p$/i.test(c) ? ' selected' : ''}>${esc(c)}</option>`).join(''); $('[data-o]', box).innerHTML = nc.map(c => `<option${/event|onset|outcome|y$/i.test(c) ? ' selected' : ''}>${esc(c)}</option>`).join(''); };
  $('[data-d]', box).onchange = fill; fill();
  $('[data-go]', box).onclick = async () => {
    const ds = st.get('datasets', $('[data-d]', box).value), rows = await st.loadRows(ds); const pj = ds.columns.indexOf($('[data-p]', box).value), oj = ds.columns.indexOf($('[data-o]', box).value);
    const items = rows.map(r => ({ p: SS.num(r[pj]), o: SS.num(r[oj]) })); const badP = items.filter(i => isFinite(i.p) && (i.p < 0 || i.p > 1)).length, badO = items.filter(i => isFinite(i.o) && i.o !== 0 && i.o !== 1).length;
    const res = $('[data-res]', box);
    if (badP) { res.innerHTML = `<p class="ferr">${badP} probabilities are outside 0–1. If they are percentages, divide by 100 first.</p>`; return; }
    if (badO) { res.innerHTML = `<p class="ferr">${badO} outcomes are not 0 or 1.</p>`; return; }
    const b = SS.brier(items); if (!b) { res.innerHTML = '<p class="ferr">No usable rows.</p>'; return; }
    res.innerHTML = `${ds.origin === 'Simulated demonstration data' ? '<p class="notice">Simulated data: this result demonstrates the method only.</p>' : ''}<p>Brier <b>${b.bs.toFixed(3)}</b> on ${b.n} rows. Base-rate baseline <b>${b.clim.toFixed(3)}</b>. Skill score <b>${isFinite(b.skill) ? b.skill.toFixed(2) : '–'}</b>. Reliability ${b.rel.toFixed(3)}, resolution ${b.res.toFixed(3)}.</p><svg class="chart" data-c2></svg><div class="btns"><button data-save>Save as validation result</button></div>`;
    RO.chart.calibration($('[data-c2]', res), b.bins);
    $('[data-save]', res).onclick = () => UI.editRecord('models', null, { preset: { name: 'Validation: ' + ds.name, dataset: ds.id, brier: +b.bs.toFixed(4), baseline: +b.clim.toFixed(4), results: `Scored ${b.n} rows (${$('[data-p]', box).value} vs ${$('[data-o]', box).value}). Reliability ${b.rel.toFixed(3)}, resolution ${b.res.toFixed(3)}.${ds.origin === 'Simulated demonstration data' ? ' SIMULATED DATA.' : ''}`, demo: ds.origin === 'Simulated demonstration data' } });
  };
};

/* ---------- MODULE 6: academic writing studio ---------- */
const TPL = {
  'Essay plan': ['Question and how you interpret it', 'Central argument (thesis)', 'Key concepts and definitions', 'Paragraph plan', 'Evidence for each point', 'Counterarguments and rebuttals', 'Conclusion'],
  'Literature review': ['Scope and search strategy', 'Main debates and themes', 'Key studies and what they show', 'Points of agreement', 'Contradictions and weaknesses', 'Research gap', 'How your study responds'],
  'Dissertation chapter': ['Purpose of the chapter', 'Chapter argument', 'Section outline', 'Evidence and data', 'Counterarguments', 'Link to the next chapter'],
  'Research proposal': ['Title and research question', 'Background and rationale', 'Literature and gap', 'Theoretical framework', 'Hypotheses', 'Methodology and data', 'Ethics and limitations', 'Timeline', 'Expected contribution'],
  'Critical argument': ['The claim under examination', 'Premises', 'Evidence offered', 'Hidden assumptions', 'Counterarguments', 'Your rebuttal or concession', 'Verdict and confidence']
};
const QC = ['The central argument is stated clearly in the introduction', 'Each paragraph makes one point with a clear topic sentence', 'Analysis outweighs description', 'Every claim is supported by evidence', 'Counterarguments are addressed fairly', 'Facts, interpretations and speculation are distinguished', 'Uncertainty is stated where it exists', 'Every in-text citation appears in the reference list, and vice versa', 'Every reference has been checked against the source', 'Harvard formatting is consistent', 'British English spelling throughout', 'Word count is within the limit', 'No quotation, statistic or page number is unverified', 'Proofread aloud once'];
M.writing = root => {
  if (M._doc && st.get('documents', M._doc)) return M.editor(root, st.get('documents', M._doc));
  M._doc = null;
  root.innerHTML = `<div class="phead"><div><h1>Academic writing studio</h1><p>Structured workspaces for essays, literature reviews, chapters, proposals and critical arguments, with references from your library and a final quality-control checklist.</p></div></div><div></div>`;
  return UI.entityView(root.lastElementChild, { coll: 'documents', open: d => { M._doc = d.id; RO.app.render(); } });
};
M.editor = (root, doc) => {
  M.noLive = true;
  const secs = TPL[doc.kind] || TPL['Essay plan'];
  const S = st.list('sources').sort((a, b) => RO.harvard.sortKey(a).localeCompare(RO.harvard.sortKey(b)));
  let d = RO.u.clone(doc); d.sections ||= {}; d.refs ||= []; d.qc ||= {};
  const total = () => secs.reduce((s, k) => s + RO.u.words(d.sections[k]), 0);
  root.innerHTML = `<div class="phead"><div><button class="link" data-back>← All writing</button><h1>${esc(d.title)}</h1><p>${esc(d.kind)}${d.due ? ' · due ' + esc(fmtD(d.due)) : ''} · <span data-wc></span> · <span data-saved class="dim">Saved</span></p></div><div class="btns"><button data-meta>Details</button><button data-md>Export Markdown</button><button data-copy>Copy text</button></div></div>
   ${d.demo ? '<p class="notice">Illustrative example document.</p>' : ''}
   <div class="split"><div>${secs.map(k => `<section class="sec"><header><h3>${esc(k)}</h3><span class="tiny dim" data-w="${esc(k)}">${RO.u.words(d.sections[k])} words</span></header><textarea data-s="${esc(k)}" aria-label="${esc(k)}">${esc(d.sections[k] || '')}</textarea></section>`).join('')}</div>
   <div><div class="panel" style="margin-bottom:12px"><h3>References</h3><input type="search" data-rq placeholder="Search library" style="margin-bottom:8px"><div data-rl style="max-height:260px;overflow:auto"></div><h4 style="margin:12px 0 6px">Reference list</h4><div data-refs class="small"></div></div>
   <div class="panel"><h3>Quality control <span class="tiny dim" data-qcn></span></h3><div data-auto class="small"></div>${QC.map((q, i) => `<label class="chk small"><input type="checkbox" data-qc="${i}"${d.qc[i] ? ' checked' : ''}><span>${esc(q)}</span></label>`).join('')}</div></div></div>`;
  const saved = $('[data-saved]', root);
  let saving = Promise.resolve(), dirty = false;
  const persist = async () => { if (!dirty) return; dirty = false; saved.textContent = 'Saving…'; try { const r = await st.put('documents', d, { silent: true }); d.updated = r.updated; saved.textContent = 'Saved'; } catch (e) { saved.textContent = 'Not saved'; UI.toast(e.message, 'err'); dirty = true; } };
  const queueSave = RO.u.debounce(() => { saving = saving.then(persist); }, 1200);
  const touch = () => { dirty = true; saved.textContent = 'Unsaved changes'; queueSave(); };
  const auto = () => {
    const w = total(); $('[data-wc]', root).textContent = w + (d.target ? ' / ' + d.target : '') + ' words';
    const refs = d.refs.map(id => st.get('sources', id)).filter(Boolean); const unv = refs.filter(s => !s.verify?.startsWith('Verified')).length, miss = refs.filter(s => RO.harvard(s).miss.length).length;
    const items = [];
    if (d.target) items.push(Math.abs(w - d.target) <= d.target * .1 ? ['ok', 'Word count within 10% of target'] : [w > d.target * 1.1 ? 'bad' : 'warn', `Word count ${w > d.target ? 'over' : 'under'} target by ${Math.abs(w - d.target)}`]);
    items.push(refs.length ? (unv ? ['warn', unv + ' cited source(s) not yet verified'] : ['ok', 'All cited sources verified']) : ['warn', 'No references attached']);
    if (miss) items.push(['bad', miss + ' reference(s) have missing details']);
    const ca = Object.entries(d.sections).filter(([k]) => /counter/i.test(k)).reduce((s, [, v]) => s + RO.u.words(v), 0); if (secs.some(k => /counter/i.test(k))) items.push(ca >= 50 ? ['ok', 'Counterarguments section developed'] : ['warn', 'Counterarguments section is thin (' + ca + ' words)']);
    $('[data-auto]', root).innerHTML = '<h4 style="margin-bottom:4px">Automatic checks</h4>' + items.map(([k, t]) => `<p style="margin:2px 0;color:${k === 'ok' ? 'var(--ok)' : k === 'bad' ? 'var(--bad)' : 'var(--warn)'}">${k === 'ok' ? '✓' : '!'} ${esc(t)}</p>`).join('') + '<h4 style="margin:10px 0 4px">Your checks</h4>';
    $('[data-qcn]', root).textContent = QC.filter((q, i) => d.qc[i]).length + ' of ' + QC.length;
    $('[data-refs]', root).innerHTML = refs.length ? refs.sort((a, b) => RO.harvard.sortKey(a).localeCompare(RO.harvard.sortKey(b))).map(s => `<div class="ref">${RO.harvard(s).html} <button class="link tiny" data-cite="${esc(s.id)}">Copy in-text citation</button></div>`).join('') : '<p class="mut">Tick sources above to build the list.</p>';
  };
  const drawLib = () => { const q = $('[data-rq]', root).value.toLowerCase(); const L = S.filter(s => !q || (s.title + ' ' + s.authors + ' ' + s.year).toLowerCase().includes(q)); $('[data-rl]', root).innerHTML = L.length ? L.map(s => `<label class="chk small"><input type="checkbox" data-ref="${esc(s.id)}"${d.refs.includes(s.id) ? ' checked' : ''}><span>${esc(RO.harvard.cite(s))} ${esc(s.title)}</span></label>`).join('') : '<p class="small mut">No sources in your library match.</p>'; };
  root.addEventListener('input', e => { const k = e.target.dataset.s; if (k != null) { d.sections[k] = e.target.value; $(`[data-w="${CSS.escape(k)}"]`, root).textContent = RO.u.words(e.target.value) + ' words'; touch(); auto(); } if (e.target.matches('[data-rq]')) drawLib(); });
  root.addEventListener('change', e => { if (e.target.dataset.ref) { const id = e.target.dataset.ref; d.refs = e.target.checked ? [...new Set([...d.refs, id])] : d.refs.filter(x => x !== id); touch(); auto(); } if (e.target.dataset.qc) { d.qc[e.target.dataset.qc] = e.target.checked; touch(); auto(); } });
  root.addEventListener('click', e => { const c = e.target.closest('[data-cite]'); if (c) UI.copy(RO.harvard.cite(st.get('sources', c.dataset.cite))); });
  const leave = async () => { M.noLive = false; await (saving = saving.then(persist)); M._doc = null; RO.app.render(); };
  $('[data-back]', root).onclick = leave;
  $('[data-meta]', root).onclick = () => UI.editRecord('documents', { ...d }, { onDone: r => { if (r) { d = { ...d, ...r }; M.noLive = false; RO.app.render(); } } });
  const md = () => `# ${d.title}\n\n_${d.kind}_\n\n` + secs.map(k => `## ${k}\n\n${d.sections[k] || ''}\n`).join('\n') + (d.refs.length ? '\n## Reference list\n\n' + d.refs.map(id => st.get('sources', id)).filter(Boolean).sort((a, b) => RO.harvard.sortKey(a).localeCompare(RO.harvard.sortKey(b))).map(s => RO.harvard(s).text).join('\n\n') + '\n' : '');
  $('[data-md]', root).onclick = () => UI.saveFile(d.title.replace(/\W+/g, '-').toLowerCase() + '.md', md(), 'text/markdown');
  $('[data-copy]', root).onclick = () => UI.copy(md());
  M.flush = () => (saving = saving.then(persist));
  drawLib(); auto();
};

/* ---------- MODULE 7: AI research assistant ---------- */
const MODES = {
  ask: ['Ask a research question', 'Answer the research question below.'],
  doc: ['Analyse a document', 'Analyse the document below: summarise its argument, identify its method and evidence, assess strengths and weaknesses, and note what it implies for my research.'],
  challenge: ['Challenge my argument', 'Act as a demanding but fair examiner. Identify the weakest points in the argument below: unsupported claims, logical gaps, alternative explanations, missing counterarguments, and evidence that would refute it. Then suggest how to strengthen it. Do not simply agree.'],
  summarise: ['Summarise a paper', 'Summarise the academic text below: research question, argument, theory, method, data, main findings, limitations, and how it fits the wider literature. Quote nothing you cannot see in the text.'],
  compare: ['Compare arguments', 'Compare the arguments or texts below: where they agree, where they differ, why (theory, method, evidence, case selection), and which is better supported.'],
  gaps: ['Identify research gaps', 'Identify research gaps in the area described below: unanswered questions, under-studied cases or regions, methodological weaknesses and data gaps. Say how confident you are and what I should check.'],
  rq: ['Develop research questions', 'Develop five to eight research questions for the topic below, from descriptive to explanatory, each with a possible hypothesis, the data it would need and its feasibility for a postgraduate project.'],
  alt: ['Alternative explanations', 'For the development or claim below, generate competing explanations from different theoretical perspectives, the observable implications of each, and the evidence that would discriminate between them.'],
  geo: ['Analyse a development', 'Analyse the geopolitical development below using: historical background, main actors, economic and institutional factors, strategic interests, domestic politics, regional and international influences, alternative scenarios with explicit uncertainty, and early-warning indicators. Label each claim as [Sourced fact], [Interpretation], [Hypothesis] or [Forecast]. If the development is after your training data, say so and rely only on what I provide.'],
  method: ['Methodology help', 'Advise on research methodology for the project below: design options, case selection, data, operationalisation, threats to validity, ethics and limitations.'],
  stats: ['Explain Python or statistics', 'Explain the Python code or statistical output below in plain British English: what it does, what each number means, the assumptions, and what it does and does not show. Point out any errors.'],
  plan: ['Generate a research plan', 'Produce a rigorous research plan for the topic below: research question options, hypotheses, theoretical framework, data and methods (with named datasets where appropriate), ethics and limitations, and a realistic timeline.'],
};
const RULES = 'You are an academic research assistant in International Relations, political science, geopolitics and conflict forecasting, covering every world region.  Label claims as [Sourced fact], [Interpretation], [Hypothesis] or [Forecast] where it helps the reader. Standards: British English; university-level reasoning; clearly separate facts, interpretations, hypotheses and speculation; state uncertainty and confidence explicitly; challenge weak arguments rather than agreeing. Never invent references, quotations, statistics, DOIs or page numbers: when you mention literature, name only works you are confident exist, mark any you are unsure of as "to verify", and say if you are unsure. You have no live news access, so say when a question depends on recent events after your training data. Use Harvard (author, year) style for any citations.';
M.assistant = root => {
  M.noLive = true;
  const a = M._ai ||= { mode: 'ask', msgs: [], ctx: '' };
  root.innerHTML = `<div class="phead"><div><h1>AI research assistant</h1><p>Analyse and summarise documents, compare arguments, find gaps, challenge hypotheses, develop questions, analyse developments, and explain Python and statistics. Answers come from Claude when the app runs inside Claude. OpenAI and direct API keys need a secure backend (planned).</p></div></div>
   <div data-avail class="notice info">Checking whether an AI connection is available…</div>
   <div class="split"><div>
    <label class="f" style="max-width:420px">Task<select id="ai_mode">${Object.entries(MODES).map(([k, [l]]) => `<option value="${k}"${a.mode === k ? ' selected' : ''}>${esc(l)}</option>`).join('')}</select></label>
    <div data-conv></div>
    <label class="f" style="margin-top:12px">Your input<textarea id="ai_in" rows="6" placeholder="Type your question, argument or topic"></textarea></label>
    <div data-docrow style="display:none;margin-top:10px"><label class="f">Document text <span class="hint">Paste text, or load a .txt or .md file. PDFs: copy the text out first.</span><textarea id="ai_doc" rows="8"></textarea></label><button data-load style="margin-top:6px">Load text file</button></div>
    <div class="btns" style="margin-top:10px"><button class="pri" data-send disabled>Send</button><button data-stop style="display:none">Stop</button><button data-new>New conversation</button></div>
   </div><div><div class="panel"><h3>Context to include</h3><p class="small mut">Optional. Adds a summary of your own records to the request so answers relate to your work. Sent only when you press Send.</p>
    <label class="f">Project<select id="ai_proj"><option value="">None</option>${st.list('projects').map(p => `<option value="${esc(p.id)}">${esc(p.title)}</option>`).join('')}</select></label>
    <label class="chk small" style="margin-top:8px"><input type="checkbox" id="ai_src"><span>Include my verified library references so it can point to sources I already hold</span></label></div>
    <div class="panel" style="margin-top:12px"><h3>Using answers responsibly</h3><ul class="small" style="padding-left:18px;margin:0"><li>Verify every reference it gives before citing it.</li><li>It has no live news; recent events need your own sources.</li><li>Use it to test your thinking, not replace it: write your own argument first.</li><li>Check your institution’s rules on declaring AI use.</li></ul></div></div></div>`;
  const conv = $('[data-conv]', root);
  const drawConv = () => { conv.innerHTML = a.msgs.map((m, i) => `<div style="margin:10px 0"><div class="tiny dim">${m.role === 'user' ? 'You' : 'Claude (AI-generated: verify before relying on it)'}</div><div class="aiout" data-i="${i}"></div>${m.role === 'assistant' ? `<div class="btns" style="margin-top:6px"><button class="link" data-copyi="${i}">Copy</button><button class="link" data-savei="${i}">Save to research notes</button></div>` : ''}</div>`).join(''); a.msgs.forEach((m, i) => { $(`[data-i="${i}"]`, conv).textContent = m.show || m.content; }); };
  drawConv();
  const setMode = k => { a.mode = k; $('[data-docrow]', root).style.display = ['doc', 'summarise', 'compare', 'stats'].includes(k) ? '' : 'none'; };
  $('#ai_mode').onchange = e => setMode(e.target.value); setMode(a.mode);
  $('[data-load]', root).onclick = async () => { const f = await UI.pickFile('.txt,.md,text/plain,text/markdown'); if (!f) return; if (f.size > 400000) { UI.toast('That file is large. Paste the most relevant section instead.', 'err'); return; } $('#ai_doc').value = await UI.readFile(f); };
  $('[data-new]', root).onclick = () => { a.msgs = []; drawConv(); };
  let sample = null, ctl = null;
  (async () => {
    try { sample = await window.claude?.use?.('sample'); } catch { sample = null; }
    if (!root.isConnected) return;
    const av = $('[data-avail]', root);
    if (!sample) { av.className = 'notice bad'; av.innerHTML = '<b>No AI connection is available in this view.</b> The assistant will not simulate answers. It works when you open the app in Claude while signed in. Meanwhile, your inputs here are not sent anywhere.'; return; }
    av.className = 'notice info'; av.innerHTML = 'Connected to Claude. The first request asks for your permission. Each request sends only what you type and the context you choose.';
    $('[data-send]', root).disabled = false;
  })();
  conv.addEventListener('click', async e => {
    const c = e.target.closest('[data-copyi]'), s = e.target.closest('[data-savei]');
    if (c) UI.copy(a.msgs[+c.dataset.copyi].content);
    if (s) { const m = a.msgs[+s.dataset.savei], q = a.msgs[+s.dataset.savei - 1]; UI.editRecord('notes', null, { preset: { kind: 'Note', title: 'AI: ' + (q?.show || '').slice(0, 70), body: `[AI-generated by Claude on ${RO.u.today()}. Verify all claims and references before use.]\n\nPrompt:\n${q?.show || ''}\n\nAnswer:\n${m.content}`, tags: ['AI-generated'], project: $('#ai_proj').value || '' } }); }
  });
  $('[data-send]', root).onclick = async () => {
    const text = $('#ai_in').value.trim(), docT = ['doc', 'summarise', 'compare', 'stats'].includes(a.mode) ? $('#ai_doc').value.trim() : '';
    if (!text && !docT) { UI.toast('Type something first.', 'err'); return; }
    if (['doc', 'summarise'].includes(a.mode) && !docT) { UI.toast('Paste or load the document text.', 'err'); return; }
    let ctx = ''; const pid = $('#ai_proj').value;
    if (pid) { const p = st.get('projects', pid); const ns = st.list('notes').filter(n => n.project === pid).slice(0, 20); ctx += `\n\nMY PROJECT: ${p.title}\nQuestion: ${p.question || ''}\nAims: ${p.summary || ''}\nMy notes:\n${ns.map(n => `- [${n.kind}] ${n.title}: ${(n.body || '').slice(0, 300)}`).join('\n')}`; }
    if ($('#ai_src').checked) { const v = st.list('sources').filter(s => s.verify?.startsWith('Verified')).slice(0, 60); ctx += `\n\nSOURCES I HOLD (verified):\n${v.map(s => '- ' + RO.harvard(s).text).join('\n')}`; }
    const first = !a.msgs.length;
    const content = (first ? RULES + '\n\nTASK: ' + MODES[a.mode][1] + ctx + '\n\n' : 'TASK NOW: ' + MODES[a.mode][1] + (ctx ? '\nUpdated context:' + ctx : '') + '\n\n') + (docT ? 'DOCUMENT:\n"""\n' + docT.slice(0, 60000) + '\n"""\n\n' : '') + 'MY INPUT:\n' + (text || '(see document)');
    a.msgs.push({ role: 'user', content, show: (docT ? '[Document: ' + RO.u.words(docT) + ' words] ' : '') + (text || '') });
    a.msgs.push({ role: 'assistant', content: '' }); drawConv(); $('#ai_in').value = '';
    const out = $(`[data-i="${a.msgs.length - 1}"]`, conv); out.textContent = 'Thinking…';
    ctl = new AbortController(); $('[data-send]', root).disabled = true; $('[data-stop]', root).style.display = '';
    try {
      const r = await sample(a.msgs.slice(0, -1).map(m => ({ role: m.role, content: m.content })), { modelTier: a.mode === 'ask' ? 'default' : 'complex', cache: false, signal: ctl.signal, onText: ({ text }) => { out.textContent = text; } });
      a.msgs[a.msgs.length - 1].content = r.text + (r.truncated ? '\n\n[Answer cut short.]' : ''); drawConv();
      st.log('Asked', 'aisaves', MODES[a.mode][0]);
    } catch (e) {
      a.msgs.pop(); a.msgs.pop(); drawConv();
      const m = e?.code === 'not_granted' ? 'Permission to use Claude was not granted.' : e?.code === 'rate_limited' ? 'Too many requests. Wait a minute and try again.' : e?.name === 'AbortError' ? 'Stopped.' : 'The request failed: ' + (e?.message || e);
      UI.toast(m, 'err'); if (e?.code === 'not_granted') { $('[data-avail]', root).className = 'notice bad'; $('[data-avail]', root).textContent = 'AI access was not granted, so the assistant is unavailable. Nothing will be simulated.'; }
      $('#ai_in').value = text;
    } finally { $('[data-send]', root).disabled = !sample; $('[data-stop]', root).style.display = 'none'; ctl = null; }
  };
  $('[data-stop]', root).onclick = () => ctl?.abort();
};

/* ---------- MODULE 8: progress and development ---------- */
const AREAS = RO.schemas.goals.fields.find(f => f.k === 'area').opts;
M.progress = root => {
  const G = st.list('goals'), S = st.list('sources');
  const rd = ['To read', 'Reading', 'Read', 'Key source'].map(k => ({ label: k, v: S.filter(s => s.read === k).length }));
  const a = AREAS.map(k => { const g = G.filter(x => x.area === k && x.status !== 'Dropped'); return { k, n: g.length, done: g.filter(x => x.status === 'Done').length, avg: g.length ? Math.round(g.reduce((s, x) => s + (+x.progress || 0), 0) / g.length) : 0, next: g.filter(x => x.status !== 'Done').sort((x, y) => (x.due || '9').localeCompare(y.due || '9'))[0] }; });
  root.innerHTML = `<div class="phead"><div><h1>Progress and development</h1><p>Assignments, dissertation milestones, skills and postgraduate preparation in one place. Record evidence for each completed goal: it becomes your portfolio.</p></div><div class="btns"><button data-path>Add a suggested Python and data path</button></div></div>
   <div class="cards" style="margin-bottom:18px">${a.map(x => `<div class="card"><h4>${esc(x.k)}</h4><div style="display:flex;justify-content:space-between" class="small mut"><span>${x.done} of ${x.n} done</span><span>${x.avg}%</span></div><div class="prog" style="margin:6px 0"><i style="width:${x.avg}%"></i></div><p class="tiny ${x.next && daysUntil(x.next.due) < 0 ? 'ferr' : 'dim'}" style="margin:0">${x.next ? 'Next: ' + esc(x.next.title) + (x.next.due ? ' (' + esc(fmtD(x.next.due)) + ')' : '') : x.n ? 'All done' : 'No goals yet'}</p></div>`).join('')}</div>
   <div class="grid g2" style="margin-bottom:18px"><div class="panel"><h3>Reading</h3>${S.length ? RO.chart.bars(rd, Math.max(...rd.map(r => r.v), 1), v => v) : '<p class="small mut">Set a reading status on sources in the library.</p>'}</div>
   <div class="panel"><h3>Upcoming</h3>${(() => { const D = M.deadlines().filter(x => daysUntil(x.d) >= -14).slice(0, 8); return D.length ? `<ul class="list">${D.map(x => `<li><span class="small">${esc(x.what)} <span class="tiny dim">${esc(x.kind)}</span></span><span class="tiny ${daysUntil(x.d) < 0 ? 'ferr' : 'mut'}">${esc(fmtD(x.d))}</span></li>`).join('')}</ul>` : '<p class="small mut">Nothing scheduled.</p>'; })()}</div></div>
   <h2 style="margin-bottom:10px">Goals</h2><div data-list></div>`;
  $('[data-path]', root).onclick = async e => {
    e.target.disabled = true;
    const path = ['Python basics: variables, lists, loops, functions', 'pandas: load, clean, filter and group a CSV', 'Visualisation with matplotlib or seaborn', 'Load and explore a UCDP or ACLED extract', 'Merge V-Dem and World Bank indicators by country-year', 'Logistic regression for conflict onset (statsmodels)', 'Out-of-sample validation with a time split', 'Score forecasts with Brier and a calibration plot', 'Publish one reproducible notebook in your portfolio'];
    try { for (let i = 0; i < path.length; i++) await st.put('goals', { title: path[i], area: 'Python and data', status: 'Not started', progress: 0, notes: 'Suggested step ' + (i + 1) + ' of ' + path.length + '. Edit or delete freely.' }, { silent: true }); st.log('Created', 'goals', 'Suggested Python and data path'); UI.toast('Nine suggested goals added.', 'ok'); } catch (er) { UI.toast(er.message, 'err'); }
  };
  return UI.entityView($('[data-list]', root), { coll: 'goals' });
};

/* ---------- data, backup and settings ---------- */
M.data = root => {
  const counts = st.COLLS.filter(c => c !== 'meta').map(c => ({ c, n: st.list(c).length })), total = counts.reduce((s, x) => s + x.n, 0);
  const demoN = st.COLLS.reduce((s, c) => s + st.list(c).filter(r => r.demo).length, 0);
  root.innerHTML = `<div class="phead"><div><h1>Data and backup</h1><p>Back up everything, restore from a backup, and manage illustrative data.</p></div></div>
   <div class="grid g2"><div class="panel"><h3>Storage</h3><p class="small">${st.mode === 'db' ? '<b style="color:var(--ok)">Saved to your private app storage.</b> Your records persist across visits and devices where you are signed in. Only you (and people you deliberately share the app with) can read them.' : '<b style="color:var(--warn)">Saved in this browser only.</b> App storage is not available in this view, so records live in this browser and are lost if you clear its data. Export backups regularly.'}</p>
    <p class="small mut">${total} records in total.</p>${RO.chart.bars(counts.filter(x => x.n).map(x => ({ label: RO.schemas[x.c].many, v: x.n })), Math.max(1, ...counts.map(x => x.n)), v => v)}</div>
   <div class="panel"><h3>Backup</h3><p class="small mut">A full JSON backup includes every record and dataset. Keep one before big changes.</p><div class="btns"><button class="pri" data-bk>Download full backup</button><button data-bkc>Copy backup as text</button></div>
    <h3 style="margin-top:18px">Restore</h3><p class="small mut"><b>Merge</b> adds the backup’s records and overwrites ones with the same id. <b>Replace</b> deletes everything first.</p><div class="btns"><button data-rs="merge">Restore: merge</button><button class="danger" data-rs="replace">Restore: replace all</button></div><div data-rsout class="small" style="margin-top:8px">${M._rsmsg ? (M._rsmsg.startsWith('!') ? `<span class="ferr">${esc(M._rsmsg.slice(1))}</span>` : esc(M._rsmsg)) : ''}</div></div>
   <div class="panel"><h3>Illustrative examples</h3><p class="small mut">${demoN} illustrative records are loaded. They use fictional places and clearly marked example values; the library examples are real publications left as “Not yet verified” so you can practise checking them.</p><div class="btns"><button data-dl ${demoN ? '' : 'disabled'} class="danger">Remove illustrative records</button><button data-da>Load illustrative examples</button></div></div>
   <div class="panel"><h3>Delete everything</h3><p class="small mut">Permanently deletes all records and datasets. Download a backup first.</p><button class="danger" data-wipe>Delete all data</button></div></div>`;
  const bk = async () => JSON.stringify(await st.backup(), null, 1);
  $('[data-bk]', root).onclick = async () => UI.saveFile('research-os-backup-' + RO.u.today() + '.json', await bk(), 'application/json');
  $('[data-bkc]', root).onclick = async () => UI.copy(await bk());
  $$('[data-rs]', root).forEach(b => {
    const go = async () => {
      const f = await UI.pickFile('.json,application/json'); if (!f) return; const out = $('[data-rsout]', root);
      M.noLive = true; let msg;
      try { const j = JSON.parse(await UI.readFile(f)); out.textContent = 'Restoring…'; const n = await st.restore(j, b.dataset.rs, (i, t) => out.textContent = `Restoring ${i} of ${t}…`); msg = `Restored ${n} records.`; UI.toast('Backup restored: ' + n + ' records.', 'ok'); }
      catch (e) { msg = '!' + (/JSON/.test(e.message) && !/backup/.test(e.message) ? 'This file is not valid JSON.' : e.message); }
      M.noLive = false; RO.app.render(); M._rsmsg = msg; const o2 = $('[data-rsout]'); if (o2) o2.innerHTML = msg.startsWith('!') ? `<span class="ferr">${esc(msg.slice(1))}</span>` : esc(msg);
    };
    if (b.dataset.rs === 'replace') UI.armed(b, go, 'Restore: replace all'); else b.onclick = go;
  });
  if (demoN) UI.armed($('[data-dl]', root), async () => { try { const n = await RO.demo.remove(); UI.toast(n + ' illustrative records removed.', 'ok'); } catch (e) { UI.toast(e.message, 'err'); } }, 'Remove illustrative records');
  $('[data-da]', root).onclick = e => { e.target.disabled = true; RO.demo.load().then(n => UI.toast(n + ' illustrative records added.', 'ok')).catch(er => UI.toast(er.message, 'err')); };
  UI.armed($('[data-wipe]', root), async () => { M.noLive = true; try { for (const c of st.COLLS) for (const r of st.list(c)) { if (c === 'datasets') await st.delRows(r); await st.del(c, r.id, { silent: true }); } UI.toast('All data deleted.', 'ok'); } catch (e) { UI.toast(e.message, 'err'); } M.noLive = false; RO.app.render(); }, 'Delete all data');
};
})();
