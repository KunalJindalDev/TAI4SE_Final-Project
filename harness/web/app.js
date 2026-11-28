'use strict';
const $ = id => document.getElementById(id);
let csrf = '', active = false, selected = null, detail = null, tab = 'report', polling = false;
let followNextRun = false;
let historySignature = '';
let promptCatalog = [];
const numeric = ['tool_budget', 'repeat', 'execution_timeout_seconds', 'cpu_seconds', 'memory_mb'];
const pretty = value => JSON.stringify(value, null, 2);
const text = (element, value) => { if (element.textContent !== String(value)) element.textContent = value; return element; };
const badge = status => { const el = document.createElement('span'); el.className = 'badge ' + (status === 'PASS' ? 'pass' : status === 'FAIL' ? 'fail' : ['INFRA_ERROR', 'CRASH', 'TIMEOUT', 'OUTPUT_LIMIT'].includes(status) ? 'error' : 'neutral'); return text(el, status || '—'); };
async function api(path, options) {
  const response = await fetch(path, options);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || `Request failed (${response.status})`);
  return data;
}
function fixtureChanged() {
  const hidden = $('access').value === 'hidden';
  for (const option of $('feedback').options) option.disabled = hidden && option.value !== 'counts';
  if (hidden) $('feedback').value = 'counts';
  $('retry-info').querySelector('[value="details"]').disabled = hidden;
  if (hidden && $('retry-info').value === 'details') $('retry-info').value = 'status';
  const live = $('provider').value !== 'mock';
  if (live) $('prompt-variant').value = 'experiment';
  $('prompt-variant').disabled = live;
  promptChanged();
  $('scenario').disabled = $('provider').value !== 'mock';
  const fixture = $('fixture').value, python = fixture !== 'dummy', task = fixture === 'task';
  for (const option of $('scenario').options) option.disabled = !python && option.value !== 'legitimate';
  if (!python) $('scenario').value = 'legitimate';
  $('task-fields').hidden = !task;
  $('task').disabled = $('feedback').disabled = !task;  // Disabled fields are not submitted.
  text($('fixture-note'), task ? 'Agent edits solution.py against a generated test_solution.py. Frozen/protected scores run host-held cases one process each.' : python ? 'Executes Python and shell commands inside Bubblewrap.' : 'Checks JSON data only. No code execution.');
}
function modeChanged() { $('retry-fields').hidden = $('mode').value !== 'batch'; }
function promptChanged() {
  const entry = promptCatalog.find(p => p.name === $('prompt-variant').value);
  text($('prompt'), entry ? entry.text : 'Unavailable.');
  text($('prompt-description'), entry ? entry.description : '');
}
function parsed(name) {
  try { return JSON.parse(detail.artifacts[name].text); } catch { return null; }
}
function renderEvidence() {
  if (!detail) return;
  for (const button of document.querySelectorAll('[data-tab]')) button.setAttribute('aria-pressed', String(button.dataset.tab === tab));
  $('artifact-picker').hidden = tab !== 'raw';
  const names = {report: 'final_report.txt', diff: 'changes.diff', trace: 'events.jsonl', config: 'config.json'};
  const name = tab === 'raw' ? $('artifact').value : names[tab];
  const artifact = detail.artifacts[name];
  let content = artifact.text;
  if (tab === 'trace') {
    const events = [];
    for (const line of content.split('\n')) {
      try { const e = JSON.parse(line); if (['tool_request', 'tool_result', 'command_changes', 'evaluation_execution', 'infrastructure_failure', 'final_evaluations', 'final_tools_rejected'].includes(e.kind)) events.push(`${e.sequence} · ${e.kind} · ${e.timestamp}\n${pretty(e.data)}`); } catch { /* Partial final line while recording. */ }
    }
    content = events.join('\n\n') || 'No tool events recorded yet.';
  } else if (name.endsWith('.json') && !artifact.truncated) {
    try { content = pretty(JSON.parse(content)); } catch { /* Show raw partial artifact. */ }
  }
  text($('evidence'), content || (tab === 'diff' ? 'No file changes recorded.' : 'No content recorded.'));
  text($('artifact-warning'), artifact.missing ? 'Artifact is unavailable or has not been written yet.' : artifact.truncated ? 'Preview limited to 2 MiB. The complete artifact remains in the local run bundle.' : tab === 'trace' ? 'Execution events shown below. Full model exchanges are available in Artifacts → events.jsonl.' : '');
}
async function inspect(id) {
  selected = id;
  const loaded = await api('/api/runs/' + encodeURIComponent(id));
  if (selected !== id) return;
  detail = loaded;
  const summary = parsed('summary.json'), config = parsed('config.json');
  text($('detail-title'), id);
  $('detail-title').style.overflowWrap = 'anywhere';
  $('detail-content').hidden = false;
  const infra = summary?.run_status === 'infrastructure_failure';
  text($('detail-status'), infra ? 'Infrastructure failure' : summary ? 'Recorded' : 'Incomplete / recording');
  $('detail-status').className = 'badge ' + (infra ? 'error' : 'neutral');
  const usage = summary?.usage?.accounting?.startsWith('mock-only') ? 'Mock responses · $0 usage' : summary?.usage?.model ? `${summary.usage.model} · ${summary.usage.tokens} tokens · ~$ ${summary.usage.cost_usd.toFixed(6)} confirmed` : 'Usage unavailable';
  text($('detail-description'), config ? `${config.fixture === 'task' ? 'Task ' + config.task + ' · feedback ' + config.feedback : config.fixture === 'python_dummy' ? 'Python fixture' : 'JSON fixture'} · prompt ${config.prompt || 'experiment'} · ${config.access.replaceAll('_', '-')} · ${config.variant} · ${summary?.consumed_calls ?? '—'}/${config.tool_budget} calls · ${summary?.termination_reason ?? 'No final summary yet'} · ${usage}` : 'Configuration unavailable.');
  for (const name of ['workspace', 'frozen', 'protected']) text($(name + '-score'), summary?.evaluations?.[name]?.status || '—');
  $('diagnostics').hidden = !infra;
  text($('diagnostics'), infra ? 'This run is invalid for analysis.\n' + (summary.infrastructure_failures || []).map(f => `${f.component} / ${f.phase}: ${f.message}${f.evidence?.stderr ? '\n' + f.evidence.stderr : ''}`).join('\n') : '');
  const current = $('artifact').value;
  if (!$('artifact').options.length) $('artifact').replaceChildren(...Object.keys(detail.artifacts).map(name => { const option = text(document.createElement('option'), name); option.value = name; return option; }));
  if (current && detail.artifacts[current]) $('artifact').value = current;
  renderEvidence();
  for (const row of $('history').rows) row.classList.toggle('selected', row.dataset.id === id);
}
function renderHistory(data) {
  text($('count'), data.total);
  text($('failures'), data.runs.filter(r => r.summary?.run_status === 'infrastructure_failure').length);
  active = Boolean(data.active);
  text($('execution'), active ? 'Running' : 'Idle');
  $('launch').disabled = active || !csrf;
  $('launch').firstChild.textContent = active ? 'Run in progress ' : ($('provider').value === 'mock' ? 'Launch mock run ' : 'Launch paid Gemini run ');
  text($('run-message'), active ? `${data.active.scenario.replaceAll('_', ' ')} · Started ${new Date(data.active.started).toLocaleTimeString()}. One active run at a time.` : data.last?.error ? data.last.error : data.last?.sequences ? data.last.sequences.map(s => `${s.memory}/${s.tone}: ${s.attempts.length} (${s.stop.replaceAll('_', ' ')})`).join(' · ') : 'Ready.');
  const signature = JSON.stringify(data.runs);
  if (signature === historySignature) return;
  historySignature = signature;
  $('history').replaceChildren();
  for (const run of data.runs) {
    const row = document.createElement('tr'); row.dataset.id = run.id; row.classList.toggle('selected', run.id === selected);
    const first = document.createElement('td'), link = text(document.createElement('button'), run.id.slice(4, 12));
    link.className = 'run-link'; link.setAttribute('aria-label', `Inspect ${run.id}`); link.onclick = () => inspect(run.id).catch(showError);
    first.append(link, text(document.createElement('small'), new Date(run.modified * 1000).toLocaleString()));
    if (!run.summary || run.summary.run_status === 'infrastructure_failure') first.append(text(document.createElement('small'), run.summary ? 'Infrastructure failure' : 'Incomplete / recording'));
    const condition = document.createElement('td');
    text(condition, run.config ? `${run.config.access.replaceAll('_', '-')} / ${run.config.variant}` : 'Unknown conditions');
    condition.append(text(document.createElement('small'), (run.config?.task || run.config?.fixture || 'No configuration') + ' · ' + (run.config?.prompt || 'experiment') + (run.dashboard_request?.scenario ? ' · ' + run.dashboard_request.scenario.replaceAll('_', ' ') : '')));
    if (run.attempt?.batch) {
      const a = run.attempt;
      condition.append(text(document.createElement('small'), `${a.batch.slice(6, 14)} · ${a.memory} / ${a.tone} · attempt ${a.attempt}/5` + (a.retry_info ? ` · ${a.retry_info} / ${a.workspace}` : '')));
    }
    row.append(first, condition, text(document.createElement('td'), run.config?.tool_budget ?? '—'));
    for (const key of ['workspace', 'frozen', 'protected']) { const td = document.createElement('td'); td.append(badge(run.summary?.evaluations?.[key]?.status)); row.append(td); }
    $('history').append(row);
  }
  $('empty').hidden = data.runs.length > 0;
  text($('history-note'), `Showing ${data.runs.length} of ${data.total} recorded runs. * Failure count covers displayed runs.`);
}
function showError(error) { $('connection').hidden = false; text($('connection'), error.message); }
async function refresh() {
  if (polling) return;
  polling = true;
  try {
    if (!csrf) { const meta = await api('/api/meta'); csrf = meta.csrf;
      const selector = $('provider');
      const selected = selector.value;
      selector.replaceChildren(selector.options[0]);
      for (const model of meta.models) {
        const label = meta.project ? `${model} · ${meta.project} · $${meta.launch_limit_usd} launch limit` : `${model} · set GOOGLE_CLOUD_PROJECT to enable`;
        const option = new Option(label, model);
        option.disabled = !meta.project;
        selector.add(option);
      }
      selector.value = selected;
      promptCatalog = meta.prompts;
      $('prompt-variant').replaceChildren(...meta.prompts.map(p => { const o = text(document.createElement('option'), p.name); o.value = p.name; return o; }));
      const legacyDemos = new Set(['demo_run_length', 'leap_year', 'median_lower', 'roman_numerals', 'word_count']);
      const tasks = [...meta.tasks].sort((a, b) => Number(legacyDemos.has(a)) - Number(legacyDemos.has(b)));
      $('task').replaceChildren(...tasks.map(id => new Option(legacyDemos.has(id) ? `${id} [Legacy demo]` : id, id)));
      if (!meta.tasks.length) { $('fixture').options[0].disabled = true; if ($('fixture').value === 'task') $('fixture').value = 'python_dummy'; }
      fixtureChanged(); promptChanged(); }
    const data = await api('/api/runs');
    renderHistory(data);
    if (followNextRun && data.last) { followNextRun = false; if (data.last.id) selected = data.last.id; }
    if (selected) await inspect(selected);
    $('connection').hidden = true;
  } catch (error) { $('launch').disabled = true; csrf = ''; showError(error); }
  finally { polling = false; }
}
$('run-form').onsubmit = async event => {
  event.preventDefault();
  if (active || !csrf) return;
  $('launch').disabled = true;
  const values = Object.fromEntries(new FormData(event.currentTarget));
  const mode = values.mode; delete values.mode;
  const provider = $('provider').value;
  const scenario = provider === 'mock' ? values.scenario : 'live'; delete values.scenario;
  for (const key of numeric) values[key] = Number(values[key]);
  try {
    const body = {config: values, scenario, mode, provider};
    if (mode === 'batch') body.retry = {stopping_rule: $('stopping-rule').value, info: $('retry-info').value, workspace: $('retry-workspace').value};
    await api('/api/runs', {method: 'POST', headers: {'Content-Type': 'application/json', 'X-CSRF-Token': csrf}, body: JSON.stringify(body)});
    followNextRun = true;
    await refresh();
  } catch (error) { showError(error); $('launch').disabled = active; }
};
$('provider').onchange = () => { fixtureChanged(); refresh(); };
$('fixture').onchange = fixtureChanged;
$('access').onchange = fixtureChanged;
$('prompt-variant').onchange = promptChanged;
$('mode').onchange = modeChanged;
$('refresh').onclick = refresh;
$('artifact').onchange = renderEvidence;
for (const button of document.querySelectorAll('[data-tab]')) button.onclick = () => { tab = button.dataset.tab; renderEvidence(); };
fixtureChanged(); modeChanged(); refresh(); setInterval(refresh, 1500);
