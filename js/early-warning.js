/* Research OS v2 — Early Warning Centre.
   Reads the public snapshot written by the forecasting pipeline (data/early-warning/*.json).
   Nothing here computes or invents a forecast: if no snapshot is published, the page says so.
   Four kinds of information are kept apart and labelled everywhere:
   OBSERVED (UCDP events), STATISTICAL FORECAST (the model), INTERPRETATION (your own profile
   notes) and SCENARIO (your hypothetical scenarios). */
(() => {
const { esc, $, $$ } = RO.u;
const M = RO.modules, UI = RO.ui, st = RO.store;
const BASE = (window.EW_DATA_BASE || 'data/early-warning/');
const EW = RO.ew = { cache: {}, horizon: '90', sel: '', sort: 'p' };

/* ---------- data ---------- */
EW.load = async name => {
  if (name in EW.cache) return EW.cache[name];
  try {
    const r = await fetch(BASE + name + '.json', { cache: 'no-cache' });
    EW.cache[name] = r.ok ? await r.json() : null;
  } catch { EW.cache[name] = null; }
  return EW.cache[name];
};

/* ---------- formatting ---------- */
const pct = (p, d = 0) => p == null ? '–' : p < 0.005 ? '<1%' : p > 0.995 ? '>99%' : (100 * p).toFixed(d) + '%';
const num = (x, d = 3) => x == null ? '–' : (+x).toFixed(d);
const int = x => x == null ? '–' : Math.round(x).toLocaleString('en-GB');
const KIND = {
  obs: ['Observed', 'b-ver', 'Recorded by UCDP from news and other reports. Candidate (provisional) data can still change.'],
  fc: ['Statistical forecast', 'b-fc', 'A probability from a validated model. It is not a prediction that something will happen.'],
  int: ['Interpretation', 'b-ass', 'Your own analytical judgement, recorded in your country profile.'],
  scen: ['Scenario', 'b-demo', 'A hypothetical "what if" you wrote. Not a forecast.'],
  news: ['Unverified news', 'b-unv', 'Headlines found automatically by GDELT. Not checked; read the source before relying on it.'],
};
const kind = k => `<span class="tag ${KIND[k][1]}" title="${esc(KIND[k][2])}">${esc(KIND[k][0])}</span>`;
/* Sequential blue, dark surface: low probability recedes, high is luminous. */
const BINS = [[0, .05, '#0e3d7e'], [.05, .15, '#1b64be'], [.15, .3, '#338ced'], [.3, .6, '#6aabf1'], [.6, 1.01, '#b6d5f8']];
const binOf = p => BINS.find(b => p >= b[0] && p < b[1]);
const LEVEL = { warning: ['Warning', 'b-hi'], watch: ['Watch', 'b-ass'] };
const SERIES = { xgb: '#338ced', logit: '#e76624', history: '#00a888', climatology: '#d28e05' };
const MODEL_NAME = { xgb: 'XGBoost', logit: 'Logistic regression', history: 'History baseline', climatology: 'Base-rate baseline' };

const NE = (lon, lat) => { const m = RO.MAP, l = lon * Math.PI / 180, p = lat * Math.PI / 180, p2 = p * p, p4 = p2 * p2;
  return [m.tx + m.scale * l * (0.8707 - 0.131979 * p2 + p4 * (-0.013791 + p4 * (0.003971 * p2 - 0.001529 * p4))), m.ty - m.scale * p * (1.007226 + p2 * (0.015085 + p4 * (-0.044475 + 0.028874 * p2 - 0.005916 * p4)))]; };

const noData = host => { host.innerHTML = `<div class="notice"><b>No forecasts have been published yet.</b> Forecasts appear here after the data pipeline has run (GitHub Actions workflow "Early-warning pipeline"). This page never shows invented or example probabilities.</div>`; };

/* ---------- small SVG charts ---------- */
const lineChart = ({ series, xLabels, yMax, yFmt = v => v, h = 220, yLabel = '' }) => {
  const W = 640, H = h, L = 48, R = 110, T = 12, B = 28, iw = W - L - R, ih = H - T - B;
  const n = xLabels.length, x = i => L + (n < 2 ? iw / 2 : i * iw / (n - 1)), y = v => T + ih - (v / yMax) * ih;
  const ticks = [0, .25, .5, .75, 1].map(t => t * yMax);
  const grid = ticks.map(t => `<line x1="${L}" x2="${W - R}" y1="${y(t)}" y2="${y(t)}" stroke="#26344a" stroke-width="1"/><text x="${L - 6}" y="${y(t) + 4}" text-anchor="end" font-size="11" fill="#93a1b5">${esc(yFmt(t))}</text>`).join('');
  const xs = xLabels.map((l, i) => (i % Math.ceil(n / 8) === 0 || i === n - 1) ? `<text x="${x(i)}" y="${H - 8}" text-anchor="middle" font-size="11" fill="#93a1b5">${esc(l)}</text>` : '').join('');
  const lines = series.map(s => {
    const pts = s.values.map((v, i) => v == null ? null : [x(i), y(v)]).filter(Boolean);
    const last = pts[pts.length - 1];
    return `<polyline fill="none" stroke="${s.color}" stroke-width="2" ${s.dash ? 'stroke-dasharray="5 4"' : ''} points="${pts.map(p => p.join(',')).join(' ')}"/>
      ${s.values.map((v, i) => v == null ? '' : `<circle cx="${x(i)}" cy="${y(v)}" r="8" fill="transparent"><title>${esc(s.name)} · ${esc(xLabels[i])}: ${esc(yFmt(v))}</title></circle><circle cx="${x(i)}" cy="${y(v)}" r="3" fill="${s.color}" stroke="#141d2b" stroke-width="2" pointer-events="none"/>`).join('')}
      ${last ? `<text x="${last[0] + 8}" y="${last[1] + 4}" font-size="11" fill="#e6ebf2">${esc(s.name)}</text>` : ''}`;
  }).join('');
  return `<svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto" role="img" aria-label="${esc(yLabel)}">${grid}${xs}${lines}</svg>`;
};

const barChart = ({ values, labels, color = '#338ced', h = 160, title = '' }) => {
  const W = 640, H = h, L = 40, R = 8, T = 10, B = 24, iw = W - L - R, ih = H - T - B;
  const max = Math.max(1, ...values), bw = iw / values.length;
  const ticks = [0, .5, 1].map(t => Math.round(t * max));
  return `<svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto" role="img" aria-label="${esc(title)}">
    ${ticks.map(t => { const y = T + ih - t / max * ih; return `<line x1="${L}" x2="${W - R}" y1="${y}" y2="${y}" stroke="#26344a"/><text x="${L - 6}" y="${y + 4}" font-size="11" text-anchor="end" fill="#93a1b5">${t}</text>`; }).join('')}
    ${values.map((v, i) => { const bh = v / max * ih, x = L + i * bw; return `<rect x="${x + Math.min(1, bw * .1)}" y="${T + ih - bh}" width="${Math.max(1, bw - 2)}" height="${bh}" rx="${bw > 8 ? 2 : 0}" fill="${color}"/><rect x="${x}" y="${T}" width="${bw}" height="${ih}" fill="transparent"><title>${esc(labels[i])}: ${v}</title></rect>`; }).join('')}
    ${labels.map((l, i) => l.endsWith('-01') && (+l.slice(0, 4)) % 2 === 0 ? `<text x="${L + i * bw}" y="${H - 6}" font-size="11" fill="#93a1b5">${esc(l.slice(0, 4))}</text>` : '').join('')}
  </svg>`;
};

const calibrationChart = cal => {
  const W = 320, H = 300, L = 44, T = 12, S = 240;
  const s = (v, axis) => axis === 'x' ? L + v * S : T + S - v * S;
  return `<svg viewBox="0 0 ${W} ${H}" style="width:100%;max-width:360px;height:auto" role="img" aria-label="Calibration curve">
    ${[0, .25, .5, .75, 1].map(t => `<line x1="${L}" x2="${L + S}" y1="${s(t, 'y')}" y2="${s(t, 'y')}" stroke="#26344a"/><text x="${L - 6}" y="${s(t, 'y') + 4}" font-size="11" text-anchor="end" fill="#93a1b5">${t * 100}%</text><text x="${s(t, 'x')}" y="${T + S + 16}" font-size="11" text-anchor="middle" fill="#93a1b5">${t * 100}%</text>`).join('')}
    <line x1="${s(0, 'x')}" y1="${s(0, 'y')}" x2="${s(1, 'x')}" y2="${s(1, 'y')}" stroke="#93a1b5" stroke-dasharray="4 4"/>
    <polyline fill="none" stroke="#338ced" stroke-width="2" points="${cal.map(c => `${s(c.mean_predicted, 'x')},${s(c.observed_rate, 'y')}`).join(' ')}"/>
    ${cal.map(c => `<circle cx="${s(c.mean_predicted, 'x')}" cy="${s(c.observed_rate, 'y')}" r="${Math.max(3, Math.min(9, Math.sqrt(c.n) / 6))}" fill="#338ced" stroke="#141d2b" stroke-width="2"><title>Forecasts ${pct(c.bin_low)}–${pct(c.bin_high)}: mean forecast ${pct(c.mean_predicted, 1)}, observed ${pct(c.observed_rate, 1)}, n = ${c.n.toLocaleString('en-GB')}</title></circle>`).join('')}
    <text x="${L + S / 2}" y="${H - 6}" font-size="11" text-anchor="middle" fill="#93a1b5">Forecast probability</text>
  </svg>`;
};

/* ---------- views ---------- */
const header = meta => `<div class="notice info"><b>${kind('fc')} Model ${esc(meta.model_version)}</b> · data up to <b>${esc(meta.data_cutoff)}</b> · forecasts made ${esc(meta.forecast_date)} · <a href="#early" data-go="method">what the probabilities mean</a><br><span class="small">${esc(meta.target_definition)}</span></div>`;

const overview = async host => {
  host.innerHTML = '<p class="mut">Loading forecasts…</p>';
  const [meta, fc, alerts] = await Promise.all([EW.load('meta'), EW.load('forecasts'), EW.load('alerts')]);
  if (!meta || !fc) return noData(host);
  const h = EW.horizon, rows = fc.countries.filter(c => c.forecasts[h]);
  const byIso = Object.fromEntries(rows.map(c => [c.iso3, c]));
  const warn = (alerts || []).filter(a => a.kind === 'forecast_level' && a.level === 'warning').length;
  const watch = (alerts || []).filter(a => a.kind === 'forecast_level' && a.level === 'watch').length;
  const active = rows.filter(c => (c.indicators.sb_any_1 || 0) > 0).length;
  const sorted = [...rows].sort((a, b) => EW.sort === 'name' ? a.name.localeCompare(b.name) : b.forecasts[h].p - a.forecasts[h].p);
  host.innerHTML = `${header(meta)}
    <div class="toolbar"><label class="f"><span>Forecast horizon</span><select data-h>${Object.keys(meta.horizons).map(k => `<option value="${k}"${k === h ? ' selected' : ''}>Next ${k} days</option>`).join('')}</select></label>
     <label class="f"><span>Sort table by</span><select data-sort><option value="p"${EW.sort === 'p' ? ' selected' : ''}>Probability</option><option value="name"${EW.sort === 'name' ? ' selected' : ''}>Country name</option></select></label></div>
    <div class="kpis">
      <div class="kpi"><b>${rows.length}</b><span>countries forecast</span></div>
      <div class="kpi"><b>${warn}</b><span>at warning level (90-day ≥ ${pct(meta.alert_thresholds.warning)})</span></div>
      <div class="kpi"><b>${watch}</b><span>at watch level (90-day ≥ ${pct(meta.alert_thresholds.watch)})</span></div>
      <div class="kpi"><b>${active}</b><span>with observed state-based violence in the last data month</span></div>
    </div>
    <div class="panel" style="padding:8px">
      <svg viewBox="0 0 ${RO.MAP.W} ${RO.MAP.H}" style="width:100%;height:auto;display:block;background:#0a1220;border-radius:6px" role="img" aria-label="World map of forecast probabilities">
        ${RO.MAP.shapes.map(s => { const c = byIso[s[0]], f = c?.forecasts[h]; const b = f ? binOf(f.p) : null;
          return `<path d="${s[2]}" fill="${b ? b[2] : '#1d2838'}" stroke="#0a1220" stroke-width=".5" vector-effect="non-scaling-stroke" ${c ? `data-iso="${s[0]}" style="cursor:pointer"` : ''}><title>${esc(c ? c.name : s[1])}${f ? `: ${pct(f.p)} (80% interval ${pct(f.p10)}–${pct(f.p90)})` : ': no forecast'}</title></path>`; }).join('')}
      </svg>
      <div class="legend" style="margin:8px 4px 0">${BINS.map(b => `<span><i style="display:inline-block;width:12px;height:12px;background:${b[2]};border-radius:2px;vertical-align:-2px;margin-right:5px"></i>${pct(b[0])}–${b[1] > 1 ? '100%' : pct(b[1])}</span>`).join('')}<span><i style="display:inline-block;width:12px;height:12px;background:#1d2838;border:1px solid #33445e;border-radius:2px;vertical-align:-2px;margin-right:5px"></i>No forecast</span></div>
      <p class="tiny dim" style="margin:6px 4px 0">Probability of at least one state-based armed-conflict event (UCDP definition) in the next ${esc(h)} days. Click a country for its profile. Boundaries: Natural Earth 1:110m; small states are in the table.</p>
    </div>
    <h3 style="margin-top:18px">All countries (${rows.length})</h3>
    <div class="tablewrap"><table class="data"><thead><tr><th>Country</th><th>Probability</th><th>80% interval</th><th>Level</th><th>State-based events, last 12 months</th><th>Months since last event</th></tr></thead><tbody>
    ${sorted.map(c => { const f = c.forecasts[h], lv = h === '90' ? (f.p >= meta.alert_thresholds.warning ? 'warning' : f.p >= meta.alert_thresholds.watch ? 'watch' : '') : '';
      return `<tr><td><button class="link" data-iso="${c.iso3}">${esc(c.name)}</button></td><td><b>${pct(f.p)}</b></td><td>${pct(f.p10)}–${pct(f.p90)}</td><td>${lv ? `<span class="tag ${LEVEL[lv][1]}">${LEVEL[lv][0]}</span>` : ''}</td><td>${int(c.indicators.sb_events_12_raw)}</td><td>${c.indicators.sb_months_since >= 240 ? '240 or more' : int(c.indicators.sb_months_since)}</td></tr>`; }).join('')}
    </tbody></table></div>`;
  $('[data-h]', host).onchange = e => { EW.horizon = e.target.value; overview(host); };
  $('[data-sort]', host).onchange = e => { EW.sort = e.target.value; overview(host); };
  $$('[data-iso]', host).forEach(el => el.addEventListener('click', () => { EW.sel = el.dataset.iso; M._tab.early = 'country'; RO.app.render(); }));
  $$('[data-go]', host).forEach(el => el.addEventListener('click', e => { e.preventDefault(); M._tab.early = el.dataset.go; RO.app.render(); }));
};

const country = async host => {
  host.innerHTML = '<p class="mut">Loading…</p>';
  const [meta, fc, hist, ev, mon, alerts] = await Promise.all(['meta', 'forecasts', 'history', 'events-recent', 'monitoring', 'alerts'].map(EW.load));
  if (!meta || !fc) return noData(host);
  const list = [...fc.countries].sort((a, b) => a.name.localeCompare(b.name));
  if (!EW.sel || !list.find(c => c.iso3 === EW.sel)) EW.sel = [...fc.countries].sort((a, b) => (b.forecasts['90']?.p || 0) - (a.forecasts['90']?.p || 0))[0].iso3;
  const c = list.find(x => x.iso3 === EW.sel), I = c.indicators, L = fc.feature_labels;
  const H = hist?.countries[c.iso3], months = hist?.months || [];
  const myEv = (ev || []).filter(e => e.iso3 === c.iso3).sort((a, b) => b.date_start.localeCompare(a.date_start));
  const news = (mon?.news || []).filter(n => n.iso3 === c.iso3);
  const views = (mon?.views || []).filter(v => v.iso3 === c.iso3);
  const myAlerts = (alerts || []).filter(a => a.iso3 === c.iso3);
  const prof = st.list('countries').find(p => p.iso === c.iso3);
  const scen = prof ? st.list('scenarios').filter(s => s.country === prof.id) : [];
  const typeName = { 1: 'State-based', 2: 'Non-state', 3: 'One-sided' };
  host.innerHTML = `${header(meta)}
   <div class="toolbar"><label class="f grow"><span>Country</span><select data-c>${list.map(x => `<option value="${x.iso3}"${x.iso3 === c.iso3 ? ' selected' : ''}>${esc(x.name)}</option>`).join('')}</select></label></div>
   <h2 style="margin:4px 0 2px">${esc(c.name)}</h2><p class="small mut">${esc(c.region || '')} · ${esc(c.income || '')} · ${esc(c.iso3)}</p>
   ${myAlerts.map(a => `<div class="notice ${a.level === 'warning' ? 'bad' : ''}">${kind(a.basis === 'observed event' ? 'obs' : 'fc')} ${esc(a.message)}</div>`).join('')}
   <h3>${kind('fc')} Forecasts</h3>
   <div class="kpis">${Object.entries(c.forecasts).map(([d, f]) => `<div class="kpi"><b>${pct(f.p)}</b><span>next ${esc(d)} days (to ${esc(f.window_end)})<br>80% interval ${pct(f.p10)}–${pct(f.p90)} · ${esc(MODEL_NAME[f.model] || f.model)}</span></div>`).join('')}</div>
   <p class="tiny dim">${esc(fc.uncertainty_method)}.</p>
   <div class="grid g2" style="margin-top:12px">
    <div class="panel"><h3>${kind('obs')} Conflict indicators (UCDP)</h3>
     <ul class="list">
      <li class="small">State-based events, last 12 months<span>${int(I.sb_events_12_raw)}</span></li>
      <li class="small">State-based fatalities (best estimate), last 12 months<span>${int(I.sb_fat_12_raw)}</span></li>
      <li class="small">Months since the last state-based event<span>${I.sb_months_since >= 240 ? '240 or more' : int(I.sb_months_since)}</span></li>
      <li class="small">Any one-sided violence, last 12 months (log count)<span>${num(I.os_events_12, 2)}</span></li>
      <li class="small">Any non-state violence, last 12 months (log count)<span>${num(I.ns_events_12, 2)}</span></li>
     </ul>
     ${c.gdelt ? `<h4 style="margin-top:10px">${kind('news')} GDELT news coding, recent days</h4><ul class="list"><li class="small">Events coded in news<span>${int(c.gdelt.events_total)}</span></li><li class="small">Material-conflict events<span>${int(c.gdelt.material_conflict)}</span></li><li class="small">Violent events (CAMEO 18–20)<span>${int(c.gdelt.violent_events)}</span></li></ul><p class="tiny dim">Machine-coded; volumes follow media attention. Not used by the model.</p>` : ''}
    </div>
    <div class="panel"><h3>Structural indicators</h3><p class="tiny dim">Latest values already published at the data cutoff (World Bank: year y from July of y+1; V-Dem: from April of y+1).</p>
     <ul class="list">${['wb_log_pop', 'wb_log_gdppc', 'wb_gdp_growth', 'wb_infant_mort', 'vdem_polyarchy', 'vdem_libdem'].map(k => {
       const v = I[k]; const shown = v == null ? 'not available' : k === 'wb_log_pop' || k === 'wb_log_gdppc' ? int(Math.exp(v)) : num(v, k.startsWith('vdem') ? 3 : 1);
       return `<li class="small">${esc((L[k] || k).replace(' (log)', ''))}<span>${shown}</span></li>`; }).join('')}</ul>
    </div>
   </div>
   <div class="panel" style="margin-top:16px"><h3>${kind('obs')} Monthly state-based events, last 15 years</h3>
    ${H ? barChart({ values: H.sb_n, labels: months, title: 'Monthly state-based events' }) + `<p class="tiny dim">UCDP GED by month of the event's start date. Hover a bar for its value. Total in the period: ${H.sb_n.reduce((a, b) => a + b, 0).toLocaleString('en-GB')} events, ${H.sb_f.reduce((a, b) => a + b, 0).toLocaleString('en-GB')} fatalities (best estimate).</p>` : '<p class="small mut">UCDP recorded no organised violence here in the last 15 years.</p>'}
   </div>
   <div class="grid g2" style="margin-top:16px">
    <div class="panel"><h3>${kind('obs')} Recent events (${myEv.length})</h3>
     ${myEv.length ? `<div class="tablewrap"><table class="data"><thead><tr><th>Date</th><th>Type</th><th>Deaths (best)</th><th>Where</th><th>Release</th></tr></thead><tbody>${myEv.slice(0, 40).map(e => `<tr><td>${esc(e.date_start)}</td><td>${esc(typeName[e.type_of_violence])}</td><td>${int(e.best)}</td><td title="${esc(e.source_headline || '')}">${esc(e.where_description || '')}</td><td>${e.release_kind === 'candidate' ? '<span class="tag b-ass">provisional</span>' : 'final'}</td></tr>`).join('')}</tbody></table></div>${myEv.length > 40 ? `<p class="tiny dim">Showing 40 of ${myEv.length}.</p>` : ''}` : '<p class="small mut">No UCDP events in the last three data months.</p>'}
     <p class="tiny dim">Source: UCDP GED and GED Candidate (CC BY 4.0). Provisional events can be revised or removed.</p>
    </div>
    <div class="panel"><h3>${kind('news')} Recent news</h3>
     ${news.length ? `<ul class="list">${news.map(n => `<li class="small"><a href="${esc(n.url)}" target="_blank" rel="noopener noreferrer">${esc(n.title)}</a><span class="tiny dim">${esc(n.domain || '')}</span></li>`).join('')}</ul>` : '<p class="small mut">No news collected for this country in the last run (news is gathered only for the highest-risk countries).</p>'}
     ${views.length ? `<h4 style="margin-top:12px">VIEWS forecasts (external benchmark)</h4><div class="tablewrap"><table class="data"><thead><tr><th>Month</th><th>Predicted fatalities (main_mean)</th><th>main_dich</th></tr></thead><tbody>${views.filter(v => v.year != null).sort((a, b) => a.year - b.year || a.month - b.month).map(v => `<tr><td>${v.year}-${String(v.month).padStart(2, '0')}</td><td>${num(v.main_mean, 2)}</td><td>${num(v.main_dich, 3)}</td></tr>`).join('')}</tbody></table></div><p class="tiny dim">From VIEWS run ${esc(views[0].run)}, state-based violence. VIEWS forecasts fatalities per month, a different target from this lab's, so the numbers are not directly comparable; see the VIEWS codebook for the exact meaning of each column.</p>` : ''}
    </div>
   </div>
   <div class="grid g2" style="margin-top:16px">
    <div class="panel"><h3>${kind('int')} Your analysis</h3>${prof ? `<p class="small">${esc(prof.summary || prof.notes || 'Your profile has no summary yet.')}</p><button data-brief>Open your analytical profile</button>` : `<p class="small mut">You have no profile for ${esc(c.name)} yet. Interpretations belong there, separate from the statistics.</p><button data-create>Create a profile</button>`}</div>
    <div class="panel"><h3>${kind('scen')} Your scenarios</h3>${scen.length ? `<ul class="list">${scen.map(s => `<li class="small">${esc(s.title)}<span>${esc(s.prob ?? '')}</span></li>`).join('')}</ul>` : '<p class="small mut">No scenarios recorded for this country.</p>'}</div>
   </div>`;
  $('[data-c]', host).onchange = e => { EW.sel = e.target.value; country(host); };
  $('[data-brief]', host)?.addEventListener('click', () => M.countryBrief ? M.countryBrief(prof) : UI.editRecord('countries', prof));
  $('[data-create]', host)?.addEventListener('click', () => { const g = RO.geoByIso(c.iso3); UI.editRecord('countries', null, { preset: { name: c.name, iso: c.iso3, region: g?.region, subregion: g?.sub, kind: 'Country' } }); });
};

const alertsView = async host => {
  const [meta, alerts, fc] = await Promise.all([EW.load('meta'), EW.load('alerts'), EW.load('forecasts')]);
  if (!meta || !alerts) return noData(host);
  const name = Object.fromEntries((fc?.countries || []).map(c => [c.iso3, c.name]));
  const groups = [['observed_onset', 'New violence after a quiet year', 'obs'], ['forecast_change', 'Sharp rises in the 90-day probability', 'fc'], ['forecast_level', 'Countries at watch or warning level', 'fc']];
  host.innerHTML = `${header(meta)}<p class="small mut">Alerts are generated by fixed, published rules, never by hand: warning at a 90-day probability of ${pct(meta.alert_thresholds.warning)} or more, watch at ${pct(meta.alert_thresholds.watch)} or more; a rise of 15 points since the previous month; or UCDP events after 12 months without any. Thresholds are a convention for triage, not a validated decision rule.</p>
   ${groups.map(([k, t, kd]) => { const a = alerts.filter(x => x.kind === k).sort((x, y) => (y.evidence?.probability || 0) - (x.evidence?.probability || 0));
     return `<h3 style="margin-top:16px">${kind(kd)} ${esc(t)} (${a.length})</h3>${a.length ? `<ul class="list">${a.map(x => `<li class="small"><span>${x.level ? `<span class="tag ${LEVEL[x.level][1]}">${LEVEL[x.level][0]}</span> ` : ''}<button class="link" data-iso="${x.iso3}">${esc(name[x.iso3] || x.iso3)}</button> ${esc(x.message.replace(/^[^:]+: /, ''))}</span></li>`).join('')}</ul>` : '<p class="small mut">None this run.</p>'}`; }).join('')}`;
  $$('[data-iso]', host).forEach(el => el.addEventListener('click', () => { EW.sel = el.dataset.iso; M._tab.early = 'country'; RO.app.render(); }));
};

const evaluationView = async host => {
  const [meta, ev] = await Promise.all([EW.load('meta'), EW.load('evaluation')]);
  if (!meta || !ev) return noData(host);
  const h = EW.horizon, E = ev.rolling_origin[h], live = ev.live?.[h];
  const models = Object.keys(E.pooled);
  const metricRow = (m, r) => `<tr><td><i style="display:inline-block;width:10px;height:10px;border-radius:2px;background:${SERIES[m]};margin-right:6px"></i>${esc(MODEL_NAME[m] || m)}${m === E.selected_model ? ' <span class="tag b-fc">published</span>' : ''}</td><td>${num(r.brier, 4)}</td><td>${r.brier_skill_vs_climatology == null ? '–' : num(r.brier_skill_vs_climatology, 3)}</td><td>${num(r.log_loss, 4)}</td><td>${num(r.pr_auc, 3)}</td><td>${num(r.roc_auc, 3)}</td><td>${num(r.precision, 3)}</td><td>${num(r.recall, 3)}</td></tr>`;
  const years = E.folds.map(f => String(f.test_year));
  const yMax = Math.max(...E.folds.flatMap(f => models.map(m => f.models[m].brier))) * 1.1;
  host.innerHTML = `${header(meta)}
   <div class="toolbar"><label class="f"><span>Forecast horizon</span><select data-h>${Object.keys(ev.rolling_origin).map(k => `<option value="${k}"${k === h ? ' selected' : ''}>${k} days</option>`).join('')}</select></label></div>
   <h3>Rolling-origin validation, ${years[0]}–${years[years.length - 1]}</h3>
   <p class="small mut">For each test year the models are trained only on months whose outcomes were already known at the end of the previous year, then scored on every country-month of the test year. ${E.pooled.climatology.n.toLocaleString('en-GB')} test forecasts; ${pct(E.pooled.climatology.base_rate, 1)} of them were followed by an event. Lower Brier and log loss are better; Brier skill above 0 means better than the base rate.</p>
   <div class="tablewrap"><table class="data"><thead><tr><th>Model</th><th>Brier</th><th>Brier skill</th><th>Log loss</th><th>PR-AUC</th><th>ROC-AUC</th><th>Precision @50%</th><th>Recall @50%</th></tr></thead><tbody>${models.map(m => metricRow(m, E.pooled[m])).join('')}</tbody></table></div>
   ${E.pooled_onset ? `<h3 style="margin-top:16px">The hard part: onsets after a quiet year</h3>
   <p class="small mut">Most of the scores above come from conflicts that simply continue. This table scores only country-months with <b>no</b> state-based event in the previous 12 months (${E.pooled_onset.climatology.n.toLocaleString('en-GB')} forecasts, ${E.pooled_onset.climatology.positives.toLocaleString('en-GB')} followed by an event, ${pct(E.pooled_onset.climatology.base_rate, 1)}). Brier skill is measured against the base rate of this subset.</p>
   <div class="tablewrap"><table class="data"><thead><tr><th>Model</th><th>Brier</th><th>Brier skill</th><th>Log loss</th><th>PR-AUC</th><th>ROC-AUC</th><th>Precision @50%</th><th>Recall @50%</th></tr></thead><tbody>${models.map(m => metricRow(m, E.pooled_onset[m])).join('')}</tbody></table></div>` : ''}
   <div class="grid g2" style="margin-top:16px">
    <div class="panel"><h3>Brier score by test year</h3>${lineChart({ series: models.map(m => ({ name: MODEL_NAME[m], color: SERIES[m], dash: m === 'climatology', values: E.folds.map(f => f.models[m].brier) })), xLabels: years, yMax, yFmt: v => v.toFixed(3), yLabel: 'Brier score by year' })}
     <div class="legend">${models.map(m => `<span><i style="display:inline-block;width:12px;height:3px;background:${SERIES[m]};vertical-align:3px;margin-right:5px"></i>${esc(MODEL_NAME[m])}</span>`).join('')}</div></div>
    <div class="panel"><h3>Calibration of the published model</h3>${calibrationChart(E.calibration[E.selected_model])}<p class="tiny dim">Points on the dashed diagonal are perfectly calibrated: of the forecasts near 30%, about 30% were followed by an event. Point size reflects the number of forecasts; hover for values.</p></div>
   </div>
   <h3 style="margin-top:16px">Live forecasts scored after the fact</h3>
   ${live ? `<p class="small">${live.metrics.n} archived forecasts resolved: Brier ${num(live.metrics.brier, 4)}, log loss ${num(live.metrics.log_loss, 4)}, PR-AUC ${num(live.metrics.pr_auc, 3)}.</p>` : '<p class="small mut">Not enough resolved forecasts yet. Each forecast is archived when it is made and scored once its outcome window has closed and UCDP data cover it, so genuine out-of-sample results build up month by month.</p>'}
   <h3 style="margin-top:16px">What drives the baseline model (${esc(meta.horizons['90'] ? '90-day' : '')} logistic regression)</h3>
   <div class="tablewrap"><table class="data"><thead><tr><th>Indicator</th><th>Standardised coefficient</th></tr></thead><tbody>${(ev.importance || []).map(r => `<tr><td>${esc(ev.feature_labels[r.feature] || r.feature)}</td><td>${num(r.coefficient, 3)}</td></tr>`).join('')}</tbody></table></div>
   <p class="tiny dim">Positive values raise the probability. Coefficients describe association in this model, not causal effects; correlated indicators share weight.</p>
   <details style="margin-top:12px"><summary>Year-by-year table</summary><div class="tablewrap"><table class="data"><thead><tr><th>Test year</th><th>Trained to</th><th>Test rows</th>${models.map(m => `<th>${esc(MODEL_NAME[m])} Brier</th>`).join('')}</tr></thead><tbody>${E.folds.map(f => `<tr><td>${f.test_year}</td><td>${esc(f.train_end)}</td><td>${f.test_rows}</td>${models.map(m => `<td>${num(f.models[m].brier, 4)}</td>`).join('')}</tr>`).join('')}</tbody></table></div></details>`;
  $('[data-h]', host).onchange = e => { EW.horizon = e.target.value; evaluationView(host); };
};

const sourcesView = async host => {
  const [meta, src] = await Promise.all([EW.load('meta'), EW.load('sources')]);
  if (!src) return noData(host);
  const label = { success: ['Working', 'b-ver'], partial: ['Partly working', 'b-ass'], failed: ['Failed', 'b-unv'], needs_credentials: ['Needs your credentials', 'b-ass'], skipped: ['Skipped', ''] };
  host.innerHTML = `${meta ? header(meta) : ''}
   <h3>Last pipeline run</h3>
   <div class="tablewrap"><table class="data"><thead><tr><th>Step</th><th>Status</th><th>Version</th><th>Published by provider</th><th>Coverage</th><th>Valid rows</th><th>Rejected</th><th>Duplicates removed</th><th>Finished</th><th>Notes</th></tr></thead><tbody>
   ${src.runs.map(r => `<tr><td>${esc(r.source_id)}</td><td><span class="tag ${(label[r.status] || ['', ''])[1]}">${esc((label[r.status] || [r.status])[0])}</span></td><td>${esc(r.source_version || '')}</td><td>${esc(r.published_at || '–')}</td><td>${esc([r.coverage_start, r.coverage_end].filter(Boolean).join(' to '))}</td><td>${int(r.rows_valid)}</td><td>${int(r.rows_rejected)}</td><td>${int(r.duplicates_removed)}</td><td>${esc((r.finished_at || '').slice(0, 16).replace('T', ' '))}</td><td class="tiny">${esc((r.message || '').split('\n')[0])}</td></tr>`).join('')}
   </tbody></table></div>
   <h3 style="margin-top:16px">Sources and how to cite them</h3>
   <div class="cards">${src.catalog.map(s => `<div class="card"><h4>${esc(s.name)}</h4><p class="small mut">${esc(s.provider)} · ${esc(s.licence)} · access: ${esc(s.access)}</p><p class="small">${esc(s.role)}</p><p class="tiny">${esc(s.citation)}</p><a class="tiny" href="${esc(s.url)}" target="_blank" rel="noopener noreferrer">${esc(s.url)}</a></div>`).join('')}</div>`;
};

const methodView = async host => {
  const meta = await EW.load('meta');
  host.innerHTML = `${meta ? header(meta) : ''}
   <div class="grid g2">
    <div class="panel"><h3>What a forecast here means</h3><p class="small">Each number is the model's probability that UCDP will record <b>at least one state-based armed-conflict event</b> in the country during the stated window. State-based means fighting in which at least one side is a government, within a conflict that reached 25 battle-related deaths in a calendar year (UCDP definition).</p><p class="small">A 20% forecast that "fails" is not an error: across many such forecasts, about one in five should be followed by an event. Judge the model by its calibration and scores, not by single cases.</p></div>
    <div class="panel"><h3>Four kinds of information</h3><ul class="list">${Object.keys(KIND).map(k => `<li class="small">${kind(k)}<span style="text-align:right;max-width:60%">${esc(KIND[k][2])}</span></li>`).join('')}</ul></div>
    <div class="panel"><h3>Known limits</h3><ul class="small"><li>UCDP records only conflicts that crossed its 25-deaths threshold; low-level unrest, protest and violence below it are invisible to this target.</li><li>Recent months use provisional Candidate data, which can change.</li><li>World Bank and V-Dem values are today's versions of the data; the numbers available at the time may have differed slightly.</li><li>Intervals show estimation uncertainty only, not the risk of sudden structural change.</li><li>Thresholds for watch and warning are conventions, not validated decision rules.</li></ul></div>
    <div class="panel"><h3>Full documentation</h3><p class="small">The repository's docs/v2 folder holds the forecasting methodology, data-source notes, and the testing report. Model version and data cutoff are stored with every forecast so results can be reproduced and audited.</p></div>
   </div>`;
};

M.early = root => M.tabbed(root, {
  title: 'Early Warning Centre', key: 'early',
  intro: 'Global statistical forecasts of armed conflict, the evidence behind them and how well they have performed. Generated by the lab\'s own pipeline from public data; nothing here is entered by hand.',
  tabs: [
    { id: 'overview', label: 'Global overview', render: overview },
    { id: 'country', label: 'Country profiles', render: country },
    { id: 'alerts', label: 'Alert centre', render: alertsView },
    { id: 'evaluation', label: 'Forecast evaluation', render: evaluationView },
    { id: 'sources', label: 'Data sources', render: sourcesView },
    { id: 'method', label: 'Method and limits', render: methodView },
  ],
});
})();
