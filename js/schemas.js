/* Research OS — record schemas (one per collection) and Harvard referencing */
(() => {
const { esc, fmtD } = RO.u;
const tag = (t, cls = '') => `<span class="tag ${cls}">${esc(t)}</span>`;
const prog = v => `<div style="display:flex;gap:8px;align-items:center"><div class="prog" style="flex:1"><i style="width:${Math.max(0, Math.min(100, +v || 0))}%"></i></div><span class="tiny">${+v || 0}%</span></div>`;
const refName = (coll, id) => { const r = RO.store.get(coll, id); return r ? RO.schemas[coll].title(r) : ''; };
const yearV = v => /^(\d{4}[a-z]?|n\.d\.)$/.test(v) ? '' : 'Use a four-digit year (optionally with a letter, e.g. 2019a) or n.d.';
const doiV = v => /^10\.\d{4,9}\/\S+$/.test(v.replace(/^https?:\/\/(dx\.)?doi\.org\//i, '')) ? '' : 'A DOI starts with 10. followed by a slash, e.g. 10.1017/…';
RO.tagHTML = tag; RO.progHTML = prog;

const CLASS = ['Verified event', 'Analytical assessment', 'Forecast', 'Unverified report'];
const classTag = c => tag(c || 'Unclassified', { 'Verified event': 'b-ver', 'Analytical assessment': 'b-ass', 'Forecast': 'b-fc', 'Unverified report': 'b-unv' }[c] || '');
RO.classTag = classTag; RO.CLASS = CLASS;

const S = RO.schemas = {
projects: { one: 'Project', many: 'Projects', title: r => r.title || 'Untitled project', sort: 'due',
  empty: 'No research projects yet.', filters: ['status', 'priority', 'discipline'],
  fields: [
    { k: 'title', label: 'Title', req: true, full: true },
    { k: 'status', label: 'Status', t: 'select', opts: ['Idea', 'Active', 'On hold', 'Writing up', 'Complete'], req: true, def: 'Active' },
    { k: 'priority', label: 'Priority', t: 'select', opts: ['High', 'Medium', 'Low'], req: true, def: 'Medium' },
    { k: 'kind', label: 'Type', t: 'select', opts: ['Essay', 'Dissertation', 'Research paper', 'Policy brief', 'Data project', 'Application / portfolio', 'Other'] },
    { k: 'discipline', label: 'Discipline', t: 'select', opts: RO.DISCIPLINES },
    { k: 'field', label: 'Subfield or topic', ph: 'e.g. Conflict forecasting' },
    { k: 'scope', label: 'Geographical scope', t: 'tags', full: true, hint: 'Countries, regions or issues, e.g. Sahel, Mali, Global', list: 'geo' },
    { k: 'themes', label: 'Themes', t: 'tags', full: true, list: 'themes' },
    { k: 'start', label: 'Start date', t: 'date' },
    { k: 'due', label: 'Deadline', t: 'date' },
    { k: 'progress', label: 'Progress', t: 'pct', hint: '0–100', def: 0 },
    { k: 'question', label: 'Main research question', t: 'textarea', rows: 2 },
    { k: 'summary', label: 'Aims and scope', t: 'textarea', rows: 3 },
    { k: 'tags', label: 'Tags', t: 'tags', full: true }],
  check: r => r.start && r.due && r.due < r.start ? { due: 'The deadline is before the start date.' } : null,
  cols: [{ k: 'title', label: 'Project' }, { k: 'scope', label: 'Scope' }, { k: 'status', label: 'Status' }, { k: 'priority', label: 'Priority', html: r => r.priority === 'High' ? tag('High', 'b-hi') : esc(r.priority) , sort: r => ({ High: 0, Medium: 1, Low: 2 })[r.priority] ?? 3 }, { k: 'due', label: 'Deadline', fmt: fmtD }, { k: 'progress', label: 'Progress', html: r => prog(r.progress), sort: r => +r.progress || 0 }] },

notes: { one: 'Research entry', many: 'Research entries', title: r => r.title || 'Untitled', sort: 'updated', sortDir: -1,
  empty: 'Nothing recorded here yet.', filters: ['project'],
  fields: [
    { k: 'title', label: 'Title', req: true, full: true },
    { k: 'kind', label: 'Kind', t: 'select', req: true, opts: ['Research question', 'Hypothesis', 'Literature review', 'Theoretical framework', 'Methodology', 'Research gap', 'Note'], def: 'Note' },
    { k: 'project', label: 'Project', t: 'ref', ref: 'projects' },
    { k: 'status', label: 'Status', t: 'select', opts: ['Draft', 'Developing', 'Settled', 'Rejected', 'Open', 'Addressed'] },
    { k: 'source', label: 'Linked source', t: 'ref', ref: 'sources' },
    { k: 'body', label: 'Content', t: 'textarea', rows: 8, hint: 'For a hypothesis: state it, the mechanism, and what evidence would falsify it.' },
    { k: 'tags', label: 'Tags', t: 'tags', full: true }],
  cols: [{ k: 'title', label: 'Title' }, { k: 'kind', label: 'Kind' }, { k: 'project', label: 'Project', fmt: v => refName('projects', v) }, { k: 'status', label: 'Status' }, { k: 'updated', label: 'Updated', fmt: v => fmtD(v?.slice(0, 10)) }] },

timeline: { one: 'Milestone', many: 'Timeline', title: r => r.title || 'Milestone', sort: 'date',
  empty: 'No milestones yet.', filters: ['project'],
  fields: [
    { k: 'title', label: 'Milestone', req: true, full: true },
    { k: 'date', label: 'Date', t: 'date', req: true },
    { k: 'project', label: 'Project', t: 'ref', ref: 'projects' },
    { k: 'done', label: 'Done', t: 'bool' },
    { k: 'notes', label: 'Notes', t: 'textarea', rows: 2 }],
  cols: [{ k: 'date', label: 'Date', fmt: fmtD }, { k: 'title', label: 'Milestone' }, { k: 'project', label: 'Project', fmt: v => refName('projects', v) }, { k: 'done', label: 'Status', html: r => r.done ? tag('Done', 'b-ver') : (RO.u.daysUntil(r.date) < 0 ? tag('Overdue', 'b-unv') : tag('To do')) }] },

priorities: { one: 'Priority', many: 'Priorities', title: r => r.title || 'Priority', sort: 'rank',
  empty: 'No priorities set.',
  fields: [
    { k: 'title', label: 'Priority', req: true, full: true },
    { k: 'rank', label: 'Rank', t: 'number', min: 1, req: true, def: 1, hint: '1 is most important' },
    { k: 'active', label: 'Current', t: 'bool', def: true },
    { k: 'notes', label: 'Why it matters now', t: 'textarea', rows: 2 }],
  cols: [{ k: 'rank', label: 'Rank', num: 1 }, { k: 'title', label: 'Priority' }, { k: 'active', label: 'Current', fmt: v => v ? 'Yes' : 'No' }] },

countries: { one: 'Profile', many: 'Country and organisation profiles', title: r => r.name || 'Unnamed', sort: 'name',
  help: 'Write profiles from sources you can cite. Record those sources, with publication dates, and rate the evidence quality. Nothing here is filled in automatically.',
  empty: 'No profiles yet. Open the world map or use “Add from world list” to start one.', filters: ['kind', 'region', 'watch', 'evq'],
  fields: [
    { k: 'name', label: 'Name', req: true },
    { k: 'kind', label: 'Kind', t: 'select', opts: ['Country', 'Territory', 'Region', 'Sub-national area', 'International organisation', 'Regional organisation', 'Alliance', 'Transregional issue'], req: true, def: 'Country' },
    { k: 'iso', label: 'ISO3 code', ph: 'e.g. MLI', v: v => /^[A-Z]{3}$/.test(v) ? '' : 'Use three capital letters.' },
    { k: 'region', label: 'Macro-region', t: 'select', opts: RO.REGIONS },
    { k: 'subregion', label: 'Subregion', t: 'select', opts: RO.SUBREGIONS },
    { k: 'watch', label: 'Watch level', t: 'select', opts: ['Routine', 'Elevated', 'High'] },
    { k: 'system', label: 'Political system and institutions', t: 'textarea', rows: 3 },
    { k: 'leadership', label: 'Political leadership and government', t: 'textarea', rows: 2, hint: 'Note the date you last checked this.' },
    { k: 'summary', label: 'Historical background', t: 'textarea', rows: 3 },
    { k: 'economy', label: 'Economic structure', t: 'textarea', rows: 3 },
    { k: 'foreign', label: 'Foreign policy', t: 'textarea', rows: 3 },
    { k: 'military', label: 'Military and security context', t: 'textarea', rows: 3 },
    { k: 'interests', label: 'International relationships and strategic interests', t: 'textarea', rows: 3 },
    { k: 'orgs', label: 'Regional and international organisations', t: 'tags', full: true, list: 'orgs' },
    { k: 'resources', label: 'Strategic resources', t: 'textarea', rows: 2 },
    { k: 'social', label: 'Social and demographic indicators', t: 'textarea', rows: 2, hint: 'With source and year for every figure.' },
    { k: 'domestic', label: 'Domestic political developments', t: 'textarea', rows: 3 },
    { k: 'risks', label: 'Geopolitical risks and uncertainties', t: 'textarea', rows: 3 },
    { k: 'sources', label: 'Sources used, with publication dates', t: 'textarea', rows: 3 },
    { k: 'evq', label: 'Evidence quality', t: 'select', opts: ['Strong: multiple independent sources', 'Moderate: some corroboration', 'Weak: single or partisan sources', 'Not yet assessed'], def: 'Not yet assessed' },
    { k: 'reviewed', label: 'Last reviewed', t: 'date', def: () => RO.u.today() },
    { k: 'tags', label: 'Tags', t: 'tags', full: true }],
  cols: [{ k: 'name', label: 'Name' }, { k: 'kind', label: 'Kind' }, { k: 'region', label: 'Region', fmt: (v, r) => [r.region, r.subregion].filter(Boolean).join(' › ') }, { k: 'watch', label: 'Watch', html: r => r.watch === 'High' ? tag('High', 'b-hi') : esc(r.watch || '') }, { k: 'evq', label: 'Evidence', fmt: v => (v || '').split(':')[0] }, { k: 'reviewed', label: 'Reviewed', fmt: fmtD }] },

actors: { one: 'Political actor', many: 'Political actors', title: r => r.name || 'Unnamed', sort: 'name',
  empty: 'No actors recorded yet.', filters: ['type', 'country'],
  fields: [
    { k: 'name', label: 'Name', req: true },
    { k: 'type', label: 'Type', t: 'select', opts: ['State', 'Government or head of state', 'Political institution', 'Military or security force', 'International organisation', 'Regional organisation', 'Alliance', 'Multinational corporation', 'Non-state armed actor', 'Political party or movement', 'Civil society', 'Individual', 'Other'], req: true },
    { k: 'country', label: 'Country or region', t: 'ref', ref: 'countries' },
    { k: 'position', label: 'Stated position', t: 'textarea', rows: 2 },
    { k: 'interests', label: 'Interests and incentives (your assessment)', t: 'textarea', rows: 3 },
    { k: 'capability', label: 'Capabilities and constraints', t: 'textarea', rows: 2 },
    { k: 'perception', label: 'How they appear to perceive others', t: 'textarea', rows: 2, hint: 'Useful for perception and misperception analysis.' }],
  cols: [{ k: 'name', label: 'Actor' }, { k: 'type', label: 'Type' }, { k: 'country', label: 'Country', fmt: v => refName('countries', v) }] },

events: { one: 'Event or assessment', many: 'Events and assessments', title: r => r.title || 'Untitled', sort: 'date', sortDir: -1,
  help: 'Classify every entry. A <b>verified event</b> is confirmed by a named, credible source. An <b>analytical assessment</b> is your (or an analyst’s) interpretation. A <b>forecast</b> is a claim about the future and needs a probability. An <b>unverified report</b> is a claim not yet confirmed.',
  empty: 'No events or assessments recorded. This module never adds live news: everything here is what you enter.', filters: ['cls', 'theme', 'country', 'type'],
  fields: [
    { k: 'title', label: 'Headline', req: true, full: true },
    { k: 'cls', label: 'Classification', t: 'select', opts: CLASS, req: true },
    { k: 'date', label: 'Date of event (or of assessment)', t: 'date', req: true },
    { k: 'country', label: 'Country or region', t: 'ref', ref: 'countries' },
    { k: 'theme', label: 'Theme', t: 'select', opts: RO.THEMES },
    { k: 'type', label: 'Category', t: 'select', opts: ['Conflict development', 'Diplomatic', 'Political', 'Economic', 'Military', 'Humanitarian', 'Historical', 'Other'] },
    { k: 'lat', label: 'Latitude', t: 'number', min: -90, max: 90, hint: 'Only if your source gives the location' },
    { k: 'lon', label: 'Longitude', t: 'number', min: -180, max: 180 },
    { k: 'confidence', label: 'Confidence', t: 'select', opts: ['High', 'Moderate', 'Low'] },
    { k: 'prob', label: 'Probability (forecasts only)', t: 'pct' },
    { k: 'source', label: 'Source (name and date)', hint: 'Required for verified events.' },
    { k: 'url', label: 'Source link', t: 'url' },
    { k: 'detail', label: 'Detail', t: 'textarea', rows: 4 },
    { k: 'against', label: 'Evidence against or alternative explanations', t: 'textarea', rows: 3 }],
  check: r => { const e = {}; if ((r.lat === '' || r.lat == null) !== (r.lon === '' || r.lon == null)) e.lon = 'Give both latitude and longitude, or neither.'; if (r.cls === 'Verified event' && !r.source) e.source = 'A verified event needs a named source.'; if (r.cls === 'Forecast' && (r.prob === '' || r.prob == null)) e.prob = 'A forecast needs a probability.'; if (r.cls !== 'Forecast' && r.prob !== '' && r.prob != null) e.prob = 'Only forecasts take a probability.'; return e; },
  cols: [{ k: 'date', label: 'Date', fmt: fmtD }, { k: 'title', label: 'Headline' }, { k: 'cls', label: 'Class', html: r => classTag(r.cls) + (r.cls === 'Forecast' && r.prob !== '' ? ' ' + esc(r.prob) + '%' : '') }, { k: 'country', label: 'Country', fmt: v => refName('countries', v) }, { k: 'confidence', label: 'Confidence' }] },

relations: { one: 'Relationship', many: 'Relationships', title: r => RO.partyName(r.a) + ' – ' + RO.partyName(r.b), sort: 'updated', sortDir: -1,
  help: 'A <b>documented relationship</b> rests on a citable record (a treaty, agreement, membership, sanctions listing, arms transfer record, official statement). An <b>analytical interpretation</b> is your reading of the relationship. Keep them separate.',
  empty: 'No relationships recorded yet.', filters: ['basis', 'domain', 'state', 'trend'],
  fields: [
    { k: 'a', label: 'Party A', t: 'party', req: true },
    { k: 'b', label: 'Party B', t: 'party', req: true },
    { k: 'domain', label: 'Domain', t: 'select', opts: ['Diplomatic', 'Economic', 'Military', 'Institutional', 'Energy', 'Other'], req: true },
    { k: 'basis', label: 'Basis', t: 'select', opts: ['Documented relationship', 'Analytical interpretation'], req: true },
    { k: 'state', label: 'Character', t: 'select', opts: ['Alliance', 'Cooperative', 'Neutral', 'Competitive', 'Strained', 'Hostile', 'Armed conflict'], req: true },
    { k: 'trend', label: 'Trend', t: 'select', opts: ['Improving', 'Stable', 'Deteriorating', 'Unclear'] },
    { k: 'date', label: 'Date established or observed', t: 'date' },
    { k: 'source', label: 'Source (name and date)' },
    { k: 'url', label: 'Source link', t: 'url' },
    { k: 'issues', label: 'Description and key issues', t: 'textarea', rows: 3 },
    { k: 'evidence', label: 'Evidence for and against this reading', t: 'textarea', rows: 3 }],
  check: r => { const e = {}; if (r.a && r.a === r.b) e.b = 'Choose two different parties.'; if (r.basis === 'Documented relationship' && !r.source) e.source = 'A documented relationship needs a source.'; return e; },
  cols: [{ k: 'a', label: 'Relationship', html: r => esc(S.relations.title(r)) }, { k: 'domain', label: 'Domain' }, { k: 'basis', label: 'Basis', html: r => r.basis === 'Documented relationship' ? tag('Documented', 'b-ver') : tag('Interpretation', 'b-ass') }, { k: 'state', label: 'Character' }, { k: 'trend', label: 'Trend', html: r => r.trend === 'Deteriorating' ? tag('Deteriorating', 'b-unv') : esc(r.trend || '') }] },

indicators: { one: 'Indicator', many: 'Indicators', title: r => r.name || 'Indicator', sort: 'name',
  empty: 'No indicators recorded.', filters: ['kind', 'country', 'status'],
  fields: [
    { k: 'name', label: 'Indicator', req: true, full: true },
    { k: 'kind', label: 'Kind', t: 'select', opts: ['Political', 'Economic', 'Early warning', 'Military', 'Social'], req: true },
    { k: 'country', label: 'Country or region', t: 'ref', ref: 'countries' },
    { k: 'status', label: 'Early-warning status', t: 'select', opts: ['Not observed', 'Watching', 'Observed'], hint: 'For early-warning indicators' },
    { k: 'value', label: 'Latest value', t: 'number' },
    { k: 'unit', label: 'Unit', ph: 'e.g. % of GDP, events/month' },
    { k: 'period', label: 'Period of the value', ph: 'e.g. 2023 or 2024-Q3' },
    { k: 'source', label: 'Data source', ph: 'e.g. World Bank WDI, V-Dem v15, ACLED' },
    { k: 'url', label: 'Source link', t: 'url' },
    { k: 'threshold', label: 'Warning threshold or signpost', t: 'textarea', rows: 2 },
    { k: 'notes', label: 'Evidence and notes', t: 'textarea', rows: 3 }],
  check: r => r.value !== '' && r.value != null && !r.source ? { source: 'A value needs its data source.' } : null,
  cols: [{ k: 'name', label: 'Indicator' }, { k: 'kind', label: 'Kind' }, { k: 'country', label: 'Country', fmt: v => refName('countries', v) }, { k: 'value', label: 'Value', html: r => r.value === '' || r.value == null ? '' : esc(r.value + (r.unit ? ' ' + r.unit : '') + (r.period ? ' (' + r.period + ')' : '')) }, { k: 'status', label: 'Status', html: r => r.status === 'Observed' ? tag('Observed', 'b-unv') : r.status === 'Watching' ? tag('Watching', 'b-ass') : esc(r.status || '') }] },

scenarios: { one: 'Scenario', many: 'Scenarios', title: r => r.title || 'Scenario', sort: 'prob', sortDir: -1,
  help: 'Scenarios for the same question and horizon should be mutually exclusive, so their probabilities should add up to about 100%. The comparison view checks this.',
  empty: 'No scenarios yet.', filters: ['country', 'set'],
  fields: [
    { k: 'title', label: 'Scenario', req: true, full: true },
    { k: 'set', label: 'Scenario set (question)', req: true, ph: 'e.g. Border dispute outcome by end of 2027' , t: 'text' },
    { k: 'country', label: 'Country or region', t: 'ref', ref: 'countries' },
    { k: 'horizon', label: 'Horizon (date)', t: 'date' },
    { k: 'prob', label: 'Probability', t: 'pct', req: true },
    { k: 'confidence', label: 'Confidence in that estimate', t: 'select', opts: ['High', 'Moderate', 'Low'] },
    { k: 'desc', label: 'Narrative', t: 'textarea', rows: 3 },
    { k: 'drivers', label: 'Key drivers', t: 'textarea', rows: 2 },
    { k: 'signposts', label: 'Signposts: what you would see first if this were unfolding', t: 'textarea', rows: 2 },
    { k: 'against', label: 'Evidence against', t: 'textarea', rows: 2 }],
  cols: [{ k: 'title', label: 'Scenario' }, { k: 'set', label: 'Set' }, { k: 'prob', label: 'Prob.', num: 1, fmt: v => v === '' ? '' : v + '%' }, { k: 'confidence', label: 'Confidence' }] },

sources: { one: 'Source', many: 'Sources', title: r => (r.title || 'Untitled') + (r.year ? ' (' + r.year + ')' : ''), sort: 'authors',
  help: 'Enter only what you have checked against the source itself, its DOI record or a library catalogue. Leave a field blank rather than guess: the Harvard reference will flag what is missing.',
  empty: 'Your library is empty.', filters: ['type', 'verify', 'read'],
  fields: [
    { k: 'type', label: 'Source type', t: 'select', req: true, opts: ['Journal article', 'Book', 'Book chapter', 'Report', 'Web page', 'Dataset', 'Thesis', 'News article', 'Working paper'], def: 'Journal article' },
    { k: 'verify', label: 'Verification status', t: 'select', req: true, opts: ['Not yet verified', 'Verified: DOI or publisher record', 'Verified: library catalogue', 'Verified: I hold a copy', 'Problem found'], def: 'Not yet verified' },
    { k: 'authors', label: 'Authors or organisation', t: 'textarea', rows: 2, hint: 'One per line as “Surname, Initials” (e.g. Fearon, J.D.) or an organisation name.' },
    { k: 'year', label: 'Year', ph: '2019 or n.d.', v: yearV },
    { k: 'title', label: 'Title', req: true, full: true },
    { k: 'container', label: 'Journal, book or website title', hint: 'Journal for articles; book title for chapters; site name for web pages.' },
    { k: 'editors', label: 'Editors (chapters)', hint: 'Surname, Initials; separated by semicolons' },
    { k: 'volume', label: 'Volume' }, { k: 'issue', label: 'Issue' },
    { k: 'pages', label: 'Pages', ph: '379–414' }, { k: 'edition', label: 'Edition', ph: '2nd' },
    { k: 'place', label: 'Place of publication' }, { k: 'publisher', label: 'Publisher or institution' },
    { k: 'doi', label: 'DOI', ph: '10.xxxx/…', v: doiV }, { k: 'url', label: 'URL', t: 'url' },
    { k: 'accessed', label: 'Date accessed', t: 'date', hint: 'For online sources' },
    { k: 'read', label: 'Reading status', t: 'select', opts: ['To read', 'Reading', 'Read', 'Key source'] },
    { k: 'abstract', label: 'Abstract or summary', t: 'textarea', rows: 3 },
    { k: 'notes', label: 'Research notes', t: 'textarea', rows: 4 },
    { k: 'theories', label: 'Theories and concepts', t: 'tags', full: true },
    { k: 'tags', label: 'Tags', t: 'tags', full: true }],
  extra: r => r.id ? `<h4 style="margin:6px 0">Harvard reference</h4><div class="ref">${RO.harvard(r).html}</div><p class="tiny dim">In text: ${esc(RO.harvard(r).cite)}</p>` : '',
  cols: [{ k: 'authors', label: 'Author(s)', fmt: (v, r) => RO.harvard.authorsShort(r) }, { k: 'year', label: 'Year' }, { k: 'title', label: 'Title' }, { k: 'type', label: 'Type' }, { k: 'verify', label: 'Verified', html: r => r.verify?.startsWith('Verified') ? tag('Verified', 'b-ver') : r.verify === 'Problem found' ? tag('Problem', 'b-unv') : tag('Unverified', 'b-ass') }] },

targets: { one: 'Forecasting target', many: 'Forecasting targets', title: r => r.question || 'Target', sort: 'resolveBy',
  help: 'A good target has a clear event, a deadline and a named resolution source. Write the base rate before your own probability.',
  empty: 'No forecasting targets yet.', filters: ['status', 'country'],
  fields: [
    { k: 'question', label: 'Forecast question', t: 'textarea', rows: 2, req: true },
    { k: 'country', label: 'Country or region', t: 'ref', ref: 'countries' },
    { k: 'kind', label: 'Target type', t: 'select', opts: ['Conflict onset', 'Escalation', 'Civil war', 'Interstate conflict', 'Political violence', 'Coup or political transition', 'Insurgency', 'Terrorism-related', 'Peace process', 'Conflict resolution or ceasefire', 'Fatalities threshold', 'Election outcome', 'Other'] },
    { k: 'resolveBy', label: 'Resolves by', t: 'date', req: true },
    { k: 'criteria', label: 'Resolution criteria and source', t: 'textarea', rows: 2, req: true },
    { k: 'base', label: 'Base rate', t: 'pct' },
    { k: 'prob', label: 'Your probability', t: 'pct', req: true },
    { k: 'indicators', label: 'Indicators selected', t: 'textarea', rows: 2 },
    { k: 'hypotheses', label: 'Hypotheses', t: 'textarea', rows: 2 },
    { k: 'assumptions', label: 'Model assumptions', t: 'textarea', rows: 2 },
    { k: 'status', label: 'Outcome', t: 'select', opts: ['Open', 'Resolved yes', 'Resolved no', 'Void'], req: true, def: 'Open' },
    { k: 'resolvedOn', label: 'Resolved on', t: 'date' },
    { k: 'history', label: 'Update history', t: 'textarea', rows: 2, hint: 'Added automatically when the probability changes.' }],
  check: r => { const e = {}; if (r.status !== 'Open' && r.status !== 'Void' && !r.resolvedOn) e.resolvedOn = 'Give the date it resolved.'; if (r.prob === 0 || r.prob === 100) e.prob = 'Avoid 0% and 100%: a single miss gives the worst possible score.'; return e; },
  before: (n, old) => { if (old.id && old.prob !== n.prob) n.history = ((n.history || '') + `\n${RO.u.today()}: ${old.prob}% → ${n.prob}%`).trim(); },
  cols: [{ k: 'question', label: 'Question' }, { k: 'prob', label: 'Prob.', num: 1, fmt: v => v === '' ? '' : v + '%' }, { k: 'resolveBy', label: 'Resolves by', fmt: fmtD }, { k: 'status', label: 'Outcome', html: r => r.status === 'Open' ? (RO.u.daysUntil(r.resolveBy) < 0 ? tag('Past due', 'b-unv') : tag('Open')) : r.status === 'Void' ? tag('Void') : tag(r.status, 'b-ver') }] },

models: { one: 'Model or scenario run', many: 'Models and validation', title: r => r.name || 'Model', sort: 'brier',
  help: 'Record each model or forecasting approach, its assumptions and how it was validated. A Brier score is only meaningful next to a baseline scored on the same test set.',
  empty: 'No models or validation results recorded.', filters: ['validation'],
  fields: [
    { k: 'name', label: 'Name', req: true },
    { k: 'target', label: 'Target', t: 'ref', ref: 'targets' },
    { k: 'method', label: 'Method', t: 'select', opts: ['Judgemental', 'Base rate', 'Logistic regression', 'Random forest', 'Gradient boosting', 'Bayesian model', 'Ensemble', 'Other'] },
    { k: 'dataset', label: 'Dataset', t: 'ref', ref: 'datasets' },
    { k: 'features', label: 'Features and indicators', t: 'textarea', rows: 2 },
    { k: 'assumptions', label: 'Assumptions', t: 'textarea', rows: 2 },
    { k: 'validation', label: 'Validation design', t: 'select', opts: ['Out-of-sample (time split)', 'Cross-validation', 'In-sample only', 'Not validated'] },
    { k: 'train', label: 'Training period' }, { k: 'test', label: 'Test period' },
    { k: 'brier', label: 'Brier score (0–1)', t: 'number', min: 0, max: 1 },
    { k: 'baseline', label: 'Baseline Brier on same test set', t: 'number', min: 0, max: 1 },
    { k: 'auc', label: 'AUC (optional)', t: 'number', min: 0, max: 1 },
    { k: 'results', label: 'Results and limitations', t: 'textarea', rows: 3 }],
  cols: [{ k: 'name', label: 'Model' }, { k: 'method', label: 'Method' }, { k: 'validation', label: 'Validation', html: r => r.validation === 'In-sample only' || r.validation === 'Not validated' ? tag(r.validation, 'b-unv') : esc(r.validation || '') }, { k: 'brier', label: 'Brier', num: 1 }, { k: 'baseline', label: 'Baseline', num: 1 }] },

datasets: { one: 'Dataset', many: 'Datasets', title: r => r.name || 'Dataset', sort: 'name', fields: [
    { k: 'name', label: 'Name', req: true },
    { k: 'origin', label: 'Origin', t: 'select', opts: ['Real data I imported', 'Simulated demonstration data'], req: true },
    { k: 'source', label: 'Source and version', ph: 'e.g. UCDP GED 24.1, downloaded 2026-12-01' },
    { k: 'notes', label: 'Notes and coding decisions', t: 'textarea', rows: 3 }],
  cols: [{ k: 'name', label: 'Dataset' }] },

documents: { one: 'Writing project', many: 'Writing', title: r => r.title || 'Untitled', sort: 'updated', sortDir: -1, filters: ['kind', 'status'],
  empty: 'No writing projects yet.',
  fields: [
    { k: 'title', label: 'Working title', req: true, full: true },
    { k: 'kind', label: 'Kind', t: 'select', req: true, opts: ['Essay plan', 'Literature review', 'Dissertation chapter', 'Research proposal', 'Critical argument'] },
    { k: 'project', label: 'Project', t: 'ref', ref: 'projects' },
    { k: 'status', label: 'Status', t: 'select', opts: ['Planning', 'Drafting', 'Revising', 'Final checks', 'Submitted'], def: 'Planning' },
    { k: 'due', label: 'Deadline', t: 'date' },
    { k: 'target', label: 'Word target', t: 'number', min: 0 }],
  cols: [{ k: 'title', label: 'Title' }, { k: 'kind', label: 'Kind' }, { k: 'status', label: 'Status' }, { k: 'due', label: 'Deadline', fmt: fmtD }, { k: 'words', label: 'Words', num: 1, html: r => { const w = Object.values(r.sections || {}).reduce((s, t) => s + RO.u.words(t), 0); return w + (r.target ? ' / ' + r.target : ''); }, sort: r => Object.values(r.sections || {}).reduce((s, t) => s + RO.u.words(t), 0) }] },

goals: { one: 'Goal', many: 'Goals', title: r => r.title || 'Goal', sort: 'due', filters: ['area', 'status'],
  empty: 'No goals yet.',
  fields: [
    { k: 'title', label: 'Goal', req: true, full: true },
    { k: 'area', label: 'Area', t: 'select', req: true, opts: ['Assignments', 'Dissertation', 'Python and data', 'Research methods', 'Reading', 'Postgraduate preparation', 'Research portfolio'] },
    { k: 'status', label: 'Status', t: 'select', opts: ['Not started', 'In progress', 'Done', 'Dropped'], req: true, def: 'Not started' },
    { k: 'due', label: 'Deadline', t: 'date' },
    { k: 'progress', label: 'Progress', t: 'pct', def: 0 },
    { k: 'evidence', label: 'Evidence of completion', t: 'textarea', rows: 2, hint: 'e.g. a notebook, a mark, a certificate, a published piece' },
    { k: 'notes', label: 'Next step', t: 'textarea', rows: 2 }],
  before: n => { if (n.status === 'Done') n.progress = 100; },
  cols: [{ k: 'title', label: 'Goal' }, { k: 'area', label: 'Area' }, { k: 'status', label: 'Status' }, { k: 'due', label: 'Deadline', fmt: fmtD }, { k: 'progress', label: 'Progress', html: r => prog(r.progress), sort: r => +r.progress || 0 }] },
};
S.risks = { one: 'Risk assessment', many: 'Risk assessments', title: r => r.title || 'Risk', sort: 'score', sortDir: -1,
  help: 'An analytical judgement, not a fact. Rate likelihood and impact over a stated horizon, and record the evidence and your confidence.',
  empty: 'No risk assessments yet.', filters: ['theme', 'country', 'trend'],
  fields: [
    { k: 'title', label: 'Risk', req: true, full: true, ph: 'e.g. Coup attempt within 12 months' },
    { k: 'country', label: 'Country, region or organisation', t: 'ref', ref: 'countries' },
    { k: 'theme', label: 'Theme', t: 'select', opts: RO.THEMES },
    { k: 'likelihood', label: 'Likelihood (1–5)', t: 'number', min: 1, max: 5, req: true },
    { k: 'impact', label: 'Impact (1–5)', t: 'number', min: 1, max: 5, req: true },
    { k: 'trend', label: 'Trend', t: 'select', opts: ['Rising', 'Stable', 'Falling', 'Unclear'] },
    { k: 'horizon', label: 'Horizon', ph: 'e.g. 12 months' },
    { k: 'confidence', label: 'Confidence', t: 'select', opts: ['High', 'Moderate', 'Low'] },
    { k: 'assessed', label: 'Assessed on', t: 'date', def: () => RO.u.today() },
    { k: 'assessment', label: 'Assessment', t: 'textarea', rows: 3 },
    { k: 'evidence', label: 'Evidence and indicators', t: 'textarea', rows: 3 },
    { k: 'against', label: 'Evidence against', t: 'textarea', rows: 2 }],
  before: n => { n.score = (+n.likelihood || 0) * (+n.impact || 0); },
  cols: [{ k: 'title', label: 'Risk' }, { k: 'country', label: 'Where', fmt: v => refName('countries', v) }, { k: 'score', label: 'L × I', num: 1, html: r => { const v = r.score || 0; return v >= 15 ? tag(v, 'b-hi') : v >= 8 ? tag(v, 'b-ass') : esc(v); } }, { k: 'trend', label: 'Trend' }, { k: 'assessed', label: 'Assessed', fmt: fmtD }] };
S.theoryapps = { one: 'Theory application', many: 'Theory applications', title: r => (r.theory || 'Theory') + ': ' + (r.case || 'case'), sort: 'case',
  help: 'Apply one framework to one case. State what the theory predicts you should observe, then judge how well the evidence fits. Doing this for several theories on the same case is the comparison.',
  empty: 'No theory applications yet.', filters: ['theory', 'fit'],
  fields: [
    { k: 'case', label: 'Case', req: true, ph: 'e.g. 2023 coup in Niger; Arctic shipping competition', list: 'geo' },
    { k: 'theory', label: 'Theory', t: 'select', opts: RO.THEORY_NAMES, req: true },
    { k: 'project', label: 'Project', t: 'ref', ref: 'projects' },
    { k: 'question', label: 'Question being explained', t: 'textarea', rows: 2 },
    { k: 'explanation', label: 'How this theory explains it', t: 'textarea', rows: 4 },
    { k: 'implications', label: 'Observable implications: what we should see if it is right', t: 'textarea', rows: 3 },
    { k: 'evidence', label: 'Evidence found', t: 'textarea', rows: 3 },
    { k: 'fit', label: 'Fit with evidence', t: 'select', opts: ['Strong', 'Mixed', 'Weak', 'Not yet assessed'], def: 'Not yet assessed' },
    { k: 'limits', label: 'What it misses or cannot explain', t: 'textarea', rows: 2 }],
  cols: [{ k: 'case', label: 'Case' }, { k: 'theory', label: 'Theory' }, { k: 'fit', label: 'Fit', html: r => r.fit === 'Strong' ? tag('Strong', 'b-ver') : r.fit === 'Weak' ? tag('Weak', 'b-unv') : esc(r.fit || '') }] };
S.aisaves = { one: 'Saved AI answer', many: 'Saved AI answers', title: r => r.title || 'AI answer', fields: [{ k: 'title', label: 'Title', req: true }], cols: [] };
S.meta = { one: 'Setting', many: 'Settings', title: r => r.id, fields: [], cols: [] };

/* ---------- Harvard referencing (Cite Them Right style) ---------- */
const H = RO.harvard = r => {
  const miss = [];
  const need = (v, name) => { if (v === '' || v == null) { miss.push(name); return { h: `<i class="miss">[${name} missing]</i>`, t: `[${name} missing]` }; } return { h: esc(v), t: String(v) }; };
  const it = o => ({ h: '<i>' + o.h + '</i>', t: o.t });
  const A = H.authorsFull(r) || null;
  const au = A ? { h: esc(A), t: A } : null;
  const yr = need(r.year, 'year');
  const ti = need(r.title, 'title');
  const parts = [];
  const head = au ? [au, { h: ' (' + yr.h + ') ', t: ' (' + yr.t + ') ' }] : null;
  const doiUrl = r.doi ? 'https://doi.org/' + r.doi.replace(/^https?:\/\/(dx\.)?doi\.org\//i, '') : '';
  const avail = () => doiUrl ? [{ h: ` Available at: ${esc(doiUrl)}`, t: ` Available at: ${doiUrl}` }] : r.url ? [{ h: ` Available at: ${esc(r.url)}`, t: ` Available at: ${r.url}` }, { h: r.accessed ? ` (Accessed: ${esc(fmtD(r.accessed))})` : ' <i class="miss">[access date missing]</i>', t: r.accessed ? ` (Accessed: ${fmtD(r.accessed)})` : ' [access date missing]' }] : [];
  if (!r.url && !r.doi && ['Web page'].includes(r.type)) miss.push('URL');
  const pubPlace = () => { const p = []; if (r.place) p.push(esc(r.place) + ': '); p.push(r.publisher ? esc(r.publisher) : '<i class="miss">[publisher missing]</i>'); if (!r.publisher) miss.push('publisher'); return { h: p.join(''), t: (r.place ? r.place + ': ' : '') + (r.publisher || '[publisher missing]') }; };
  const start = head || [{ h: it(ti).h + ' (' + yr.h + ')', t: ti.t + ' (' + yr.t + ')' }];
  const T = r.type;
  if (!A) miss.push('author');
  const q = s => ({ h: '‘' + s.h + '’', t: '‘' + s.t + '’' });
  if (T === 'Journal article' || T === 'News article') {
    const jn = need(r.container, T === 'News article' ? 'newspaper' : 'journal');
    if (head) parts.push(...head, q(ti), { h: ', ', t: ', ' }); else parts.push(...start, { h: ', ', t: ', ' });
    parts.push(it(jn));
    if (r.volume) parts.push({ h: ', ' + esc(r.volume) + (r.issue ? '(' + esc(r.issue) + ')' : ''), t: ', ' + r.volume + (r.issue ? '(' + r.issue + ')' : '') });
    if (r.pages) parts.push({ h: ', pp. ' + esc(r.pages), t: ', pp. ' + r.pages });
    parts.push({ h: '.', t: '.' }, ...avail());
  } else if (T === 'Book' || T === 'Thesis') {
    if (head) parts.push(...head, it(ti)); else parts.push(...start);
    if (T === 'Thesis') parts.push({ h: '. Thesis', t: '. Thesis' });
    parts.push({ h: '. ', t: '. ' });
    if (r.edition) parts.push({ h: esc(r.edition) + ' edn. ', t: r.edition + ' edn. ' });
    parts.push(pubPlace(), { h: '.', t: '.' }, ...avail());
  } else if (T === 'Book chapter') {
    const bk = need(r.container, 'book title');
    const ed = r.editors ? r.editors.split(';').map(s => s.trim()).filter(Boolean) : [];
    if (!ed.length) miss.push('editors');
    const eds = ed.length ? H.join(ed) + (ed.length > 1 ? ' (eds) ' : ' (ed.) ') : '[editors missing] ';
    if (head) parts.push(...head, q(ti)); else parts.push(...start);
    parts.push({ h: ', in ' + (ed.length ? esc(eds) : '<i class="miss">[editors missing]</i> '), t: ', in ' + eds }, it(bk), { h: '. ', t: '. ' }, pubPlace());
    if (r.pages) parts.push({ h: ', pp. ' + esc(r.pages), t: ', pp. ' + r.pages });
    else miss.push('pages');
    parts.push({ h: '.', t: '.' }, ...avail());
  } else if (T === 'Report' || T === 'Working paper') {
    if (head) parts.push(...head, it(ti)); else parts.push(...start);
    if (T === 'Working paper' && r.container) parts.push({ h: '. ' + esc(r.container), t: '. ' + r.container });
    parts.push({ h: '. ', t: '. ' }, pubPlace(), { h: '.', t: '.' }, ...avail());
  } else if (T === 'Dataset') {
    if (head) parts.push(...head, it(ti)); else parts.push(...start);
    parts.push({ h: (r.edition ? ' (version ' + esc(r.edition) + ')' : '') + ' [Dataset]. ', t: (r.edition ? ' (version ' + r.edition + ')' : '') + ' [Dataset]. ' });
    if (r.publisher) parts.push({ h: esc(r.publisher) + '.', t: r.publisher + '.' });
    parts.push(...avail());
    if (!r.url && !r.doi) miss.push('URL or DOI');
  } else { /* Web page */
    if (head) parts.push(...head, it(ti)); else parts.push(...start);
    parts.push({ h: '.', t: '.' }, ...avail());
  }
  const html = parts.map(p => p.h).join('').replace(/\.\./g, '.').replace(/\s+/g, ' ').trim();
  const text = parts.map(p => p.t).join('').replace(/\.\./g, '.').replace(/\s+/g, ' ').trim();
  return { html, text, miss: [...new Set(miss)], cite: H.cite(r) };
};
H.list = r => String(r.authors || '').split('\n').map(s => s.trim()).filter(Boolean);
H.join = a => a.length === 1 ? a[0] : a.length === 2 ? a[0] + ' and ' + a[1] : a.slice(0, -1).join(', ') + ' and ' + a[a.length - 1];
H.authorsFull = r => { const a = H.list(r); if (!a.length) return ''; return a.length >= 4 ? a[0] + ' et al.' : H.join(a); };
H.surname = s => s.split(',')[0].trim();
H.authorsShort = r => { const a = H.list(r).map(H.surname); if (!a.length) return ''; return a.length >= 4 ? a[0] + ' et al.' : H.join(a); };
H.cite = r => '(' + (H.authorsShort(r) || (r.title ? '‘' + r.title + '’' : '[author missing]')) + ', ' + (r.year || 'n.d.') + ')';
H.sortKey = r => (H.authorsShort(r) || r.title || '').toLowerCase() + ' ' + (r.year || '');
})();
