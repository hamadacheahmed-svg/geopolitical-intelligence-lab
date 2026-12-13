/* Research OS — illustrative examples (fictional places, every record flagged demo:true) and the starter early-warning checklist */
(() => {
const st = RO.store, T = RO.u.today, D = n => RO.u.addDays(T(), n);
RO.demo = {};
RO.demo.EW = [
  ['Troop movements or exercises near a border or contested area', 'Official notices, open-source imagery reporting'],
  ['Reserve call-ups or mobilisation orders', 'Official decrees and press'],
  ['Rising count of recorded violent events', 'ACLED or UCDP GED exports'],
  ['Military incidents: airspace, maritime or border clashes', 'ACLED, official statements'],
  ['Leaders make public commitments that are costly to reverse', 'Speeches and official statements'],
  ['Hardliners appointed to security or foreign policy posts', 'Government appointments'],
  ['Diplomatic channels downgraded or closed', 'Foreign ministry statements'],
  ['Mediation offers rejected or talks collapse', 'UN and regional organisation reporting'],
  ['New sanctions, embargoes or trade cut-offs', 'Official sanctions lists'],
  ['Sharp currency fall, inflation or fiscal shock', 'World Bank, IMF, central bank data'],
  ['Contested election, succession crisis or emergency rule', 'Electoral calendars, decrees, V-Dem'],
  ['External patron signals support for escalation', 'Statements, arms transfer reporting']
];
const ids = {};
const put = async (c, key, r) => { const s = await st.put(c, { ...r, demo: true }, { silent: true }); if (key) ids[key] = s.id; return s; };
RO.demo.load = async () => {
  let n = 0; const p = async (...a) => { await put(...a); n++; };
  await p('projects', 'proj', { title: 'Illustrative: Anticipation and escalation in interstate crises', status: 'Active', priority: 'High', kind: 'Dissertation', discipline: 'International Relations', field: 'Conflict forecasting', scope: ['Global'], themes: ['International conflict and security'], start: D(-30), due: D(120), progress: 25, question: 'How do leaders’ expectations about an adversary’s future intentions shape escalation decisions in interstate crises?', summary: 'An example project showing how questions, hypotheses, sources, forecasts and writing link together. Replace it with your own.' });
  await p('notes', null, { title: 'Do anticipatory threat assessments make escalation more likely?', kind: 'Research question', project: ids.proj, status: 'Developing', body: 'Example entry.' });
  await p('notes', null, { title: 'H1: Pessimistic forecasts of adversary intent increase the probability of military mobilisation', kind: 'Hypothesis', project: ids.proj, status: 'Draft', body: 'Mechanism: preventive motivation under a closing window. Falsified if mobilisation is unrelated to measured pessimism once capabilities are controlled for. Example entry.' });
  await p('notes', null, { title: 'Few studies measure leaders’ expectations directly', kind: 'Research gap', project: ids.proj, status: 'Open', body: 'Example entry. Check this claim against a systematic search before relying on it.' });
  await p('timeline', null, { title: 'Literature review draft', date: D(21), project: ids.proj, done: false });
  await p('timeline', null, { title: 'Research proposal submitted', date: D(-5), project: ids.proj, done: true });
  await p('priorities', null, { title: 'Finish the literature review chapter', rank: 1, active: true, notes: 'Example priority.' });
  await p('priorities', null, { title: 'Practise Brier scoring on 20 short-horizon forecasts', rank: 2, active: true });
  await p('countries', 'n', { name: 'Northland (fictional)', kind: 'Country', region: 'Global and transregional', subregion: 'Global', watch: 'Elevated', system: 'Fictional presidential republic used for illustration.', summary: 'Fictional. Shares a disputed river border with Southland.', evq: 'Not yet assessed', sources: 'None: fictional example.', reviewed: T() });
  await p('countries', 's', { name: 'Southland (fictional)', kind: 'Country', region: 'Global and transregional', subregion: 'Global', watch: 'Routine', summary: 'Fictional neighbour of Northland.', evq: 'Not yet assessed', sources: 'None: fictional example.', reviewed: T() });
  await p('actors', 'a1', { name: 'Northland Defence Council (fictional)', type: 'Military or security force', country: ids.n, interests: 'Example: secure the river crossings.' });
  await p('relations', null, { a: 'countries:' + ids.n, b: 'countries:' + ids.s, domain: 'Diplomatic', basis: 'Documented relationship', state: 'Strained', trend: 'Deteriorating', date: D(-60), source: 'Illustrative: fictional treaty record', issues: 'Example of a documented relationship.' });
  await p('relations', null, { a: 'actors:' + ids.a1, b: 'countries:' + ids.s, domain: 'Military', basis: 'Analytical interpretation', state: 'Hostile', trend: 'Unclear', issues: 'Example of an interpretation.' });
  await p('events', null, { title: 'Northland announces border exercise (fictional)', cls: 'Verified event', date: D(-10), country: ids.n, theme: 'International conflict and security', type: 'Military', confidence: 'High', source: 'Illustrative source, fictional', detail: 'Example of a verified event: it names its source.' });
  await p('events', null, { title: 'Exercise likely aimed at signalling resolve, not invasion (fictional)', cls: 'Analytical assessment', date: D(-9), country: ids.n, theme: 'International conflict and security', confidence: 'Moderate', against: 'Example: troop numbers exceed those of past exercises.' });
  await p('events', null, { title: 'Armed clash on the river border before year end (fictional)', cls: 'Forecast', date: D(-8), country: ids.n, theme: 'International conflict and security', prob: 20, confidence: 'Low' });
  await p('indicators', null, { name: 'Troop movements near the border', kind: 'Early warning', country: ids.n, status: 'Observed', notes: 'Illustrative.' });
  await p('indicators', null, { name: 'Diplomatic channels downgraded', kind: 'Early warning', country: ids.n, status: 'Watching', notes: 'Illustrative.' });
  for (const [t, pr] of [['Status quo holds', 55], ['Limited clash, quickly contained', 30], ['Sustained armed conflict', 15]]) await p('scenarios', null, { title: t, set: 'Northland–Southland border by year end (fictional)', country: ids.n, prob: pr, confidence: 'Low', horizon: D(180) });
  await p('risks', null, { title: 'Border clash within 6 months (fictional)', country: ids.n, theme: 'International conflict and security', likelihood: 2, impact: 4, score: 8, trend: 'Rising', horizon: '6 months', confidence: 'Low', assessed: T() });
  await p('risks', null, { title: 'Currency crisis in Southland (fictional)', country: ids.s, theme: 'Economic and financial developments', likelihood: 3, impact: 3, score: 9, trend: 'Stable', horizon: '12 months', confidence: 'Moderate', assessed: T() });
  const src = [
    { type: 'Journal article', authors: 'Fearon, J.D.', year: '1995', title: 'Rationalist explanations for war', container: 'International Organization', volume: '49', issue: '3', pages: '379–414', theories: ['Bargaining model of war'] },
    { type: 'Book', authors: 'Jervis, R.', year: '1976', title: 'Perception and Misperception in International Politics', place: 'Princeton', publisher: 'Princeton University Press', theories: ['Misperception', 'Foreign Policy Analysis'] },
    { type: 'Book', authors: 'Tetlock, P.E.\nGardner, D.', year: '2015', title: 'Superforecasting: The Art and Science of Prediction', place: 'New York', publisher: 'Crown', theories: ['Forecasting'] },
    { type: 'Journal article', authors: 'Brier, G.W.', year: '1950', title: 'Verification of forecasts expressed in terms of probability', container: 'Monthly Weather Review', volume: '78', issue: '1', pages: '1–3', theories: ['Forecast evaluation'] },
    { type: 'Journal article', authors: 'Ward, M.D.\nGreenhill, B.D.\nBakke, K.M.', year: '2010', title: 'The perils of policy by p-value: predicting civil conflicts', container: 'Journal of Peace Research', volume: '47', issue: '4', pages: '363–375', theories: ['Conflict forecasting'] }];
  for (const s of src) await p('sources', null, { ...s, verify: 'Not yet verified', read: 'To read', notes: 'Real publication added as an example. Practise verifying it against a catalogue or DOI record.' });
  for (const [q, pr, stt, k] of [['Will Northland and Southland sign a border protocol by the deadline? (fictional)', 30, 'Resolved no', 'Agreement or ceasefire'], ['Will Northland hold its scheduled election on time? (fictional)', 80, 'Resolved yes', 'Election outcome'], ['Will an armed clash occur on the river border? (fictional)', 20, 'Resolved no', 'Escalation'], ['Will Southland request IMF support? (fictional)', 40, 'Open', 'Other']])
    await p('targets', null, { question: q, country: ids.n, kind: k, resolveBy: stt === 'Open' ? D(90) : D(-3), criteria: 'Illustrative criteria.', base: 30, prob: pr, status: stt, resolvedOn: stt === 'Open' ? '' : D(-3) });
  await p('models', null, { name: 'Illustrative: judgemental forecasts vs base rate', method: 'Judgemental', validation: 'Out-of-sample (time split)', brier: 0.18, baseline: 0.21, results: 'Example numbers to show the comparison chart. Not a real result.' });
  await p('theoryapps', null, { case: 'Northland–Southland border crisis (fictional)', theory: 'Structural realism', project: ids.proj, explanation: 'Example: shifting relative capabilities create a window of opportunity.', implications: 'Escalation should follow measurable shifts in military balance.', fit: 'Not yet assessed' });
  await p('theoryapps', null, { case: 'Northland–Southland border crisis (fictional)', theory: 'Foreign Policy Analysis', project: ids.proj, explanation: 'Example: the defence council’s organisational interests push for exercises.', implications: 'Escalatory moves should track bureaucratic power, not the balance.', fit: 'Not yet assessed' });
  await p('documents', null, { title: 'Illustrative essay plan: Do expectations cause wars?', kind: 'Essay plan', project: ids.proj, status: 'Planning', due: D(30), target: 2500, sections: { 'Central argument (thesis)': 'Example: expectations matter mainly through commitment problems, not misperception alone.' }, refs: [], qc: {} });
  for (const [t, a, s, pr] of [['Complete pandas basics', 'Python and data', 'In progress', 40], ['Draft research proposal', 'Dissertation', 'Done', 100], ['Shortlist five postgraduate programmes', 'Postgraduate preparation', 'Not started', 0]]) await p('goals', null, { title: t, area: a, status: s, progress: pr, due: D(45) });
  st.log('Created', 'meta', n + ' illustrative example records');
  return n;
};
RO.demo.remove = async () => { let n = 0; for (const c of st.COLLS) for (const r of st.list(c).filter(r => r.demo)) { if (c === 'datasets') await st.delRows(r); await st.del(c, r.id, { silent: true }); n++; } st.log('Deleted', 'meta', n + ' illustrative records'); return n; };
})();
