'use strict';
(() => {
  let agents = [], snapshot = '', fetching = false, revision = 0, overrides = {};
  const button = (title, action) => {
    const b = el('button', title);
    b.onclick = action;
    return b;
  };

  function rows(id, items, empty) {
    const container = $(id);
    container.replaceChildren();
    if (!items.length) container.append(el('div', empty, 'empty'));
    items.forEach((item, index) => {
      const row = el('article', undefined, 'desk-row');
      const body = el('div'), controls = el('div', undefined, 'actions');
      const task = id === 'ranked-tasks';
      body.append(el('span', task ? '#' + (index + 1) + ' · ' + item.priority : item.status, 'badge'),
        el('h3', task ? item.title : item.label), el('p', item.detail));
      if (task) controls.append(button('Plan', () => openPlan(item.kind)));
      controls.append(button('Open', () => setTab(item.target)));
      row.append(body, controls);
      container.append(row);
    });
  }

  async function update() {
    if (fetching) return;
    fetching = true;
    try {
      const data = await api('/api/dashboard');
      $('dashboard-error').hidden = true;
      const key = JSON.stringify(data);
      if (snapshot === key) return;
      snapshot = key;
      agents = data.agents;
      $('brief').textContent = data.brief;
      rows('ranked-tasks', data.tasks, 'All clear. New suggestions will appear here.');
      rows('monitor-list', data.sessions, 'No recent agent activity.');
      const tools = agents.filter(a => a.installed).map(a => el('span', a.label, 'pill'));
      $('tools-found').replaceChildren(...(tools.length ? tools : [el('span', 'No supported CLI detected')]));
      const priced = data.outcomes.filter(o => Number.isInteger(o.cost_microusd));
      const total = priced.reduce((sum, o) => sum + o.cost_microusd, 0) / 1e6;
      const count = data.outcomes.length;
      $('feedback-summary').textContent = count
        ? data.outcomes.filter(o => o.success).length + ' of ' + count + ' reported stages worked.' : '';
      if (priced.length) $('feedback-summary').textContent +=
        ' Reported cost $' + total.toFixed(4) + ' across ' + priced.length + ' priced stages.';
    } catch (e) {
      $('dashboard-error').hidden = false;
      $('dashboard-error').textContent = 'Activity may be stale. ' + e.message;
    } finally { fetching = false; }
  }

  function field(stage, title, key, options) {
    const label = el('label', title);
    const input = el(options ? 'select' : 'input');
    for (const [value, name] of options || []) {
      const option = el('option', name);
      option.value = value;
      input.append(option);
    }
    input.value = stage[key] || '';
    input.maxLength = 96;
    input.oninput = () => {
      overrides[stage.id] ??= {};
      if (input.value.trim()) overrides[stage.id][key] = input.value.trim();
      else delete overrides[stage.id][key];
      revision++;
      $('plan-status').textContent = 'Assignments changed. Build the plan to refresh briefs and feedback.';
      $('manual-copy').hidden = true;
      for (const b of actions) b.disabled = true;
    };
    label.append(input);
    return label;
  }

  let actions = [];
  function stageCard(id, stage, index, version) {
    const card = el('article', undefined, 'stage');
    const choices = agents.map(a => [a.id, a.label + (a.installed ? '' : ' (missing)')]);
    card.append(el('span', 'STEP 0' + (index + 1), 'eyebrow'), el('h3', stage.label));
    if ($('plan-mode').value === 'custom') {
      if (!stage.agent) choices.unshift(['', 'Unassigned']);
      card.append(field(stage, 'Agent', 'agent', choices), field(stage, 'Model', 'model'),
        field(stage, 'Effort', 'effort', [['low','Low'],['medium','Medium'],['high','High']]));
    } else {
      const name = choices.find(([value]) => value === stage.agent)?.[1] || 'Unassigned';
      card.append(el('strong', name), el('span', stage.model + ' · ' + stage.effort + ' effort', 'badge'));
    }
    const ref = {id, stage: stage.id};
    const status = el('p', '');
    status.setAttribute?.('role', 'status');
    const brief = async () => {
      const {text} = await api('/api/handoff', ref);
      const context = $('stage-context').value.trim();
      return context ? text + '\n\nUser-selected evidence:\n' + context : text;
    };
    const copy = button('Copy brief', async () => {
      try {
        const text = await brief();
        if (revision !== version) return;
        try { await navigator.clipboard.writeText(text); status.textContent = 'Copied.'; }
        catch {
          $('brief-text').value = text;
          $('manual-copy').hidden = false;
          $('brief-text').select();
        }
      } catch (e) { status.textContent = e.message; }
    });
    const feedback = el('div', undefined, 'actions');
    const ratings = [true, false].map(success => button(success ? 'Worked' : 'Failed', async () => {
      for (const b of ratings) b.disabled = true;
      try {
        await api('/api/outcome', {...ref, success});
        feedback.replaceChildren(el('span', success ? 'Reported success' : 'Reported failure'));
        await update();
      } catch (e) {
        status.textContent = e.message;
        if (revision === version) for (const b of ratings) b.disabled = false;
      }
    }));
    feedback.append(...ratings);
    actions.push(copy, ...ratings);
    card.append(el('p', stage.reason), copy);
    if (index === 0 && ['codex', 'claude'].includes(stage.agent)) {
      const start = button('Prepare first stage', async () => {
        start.disabled = true;
        try {
          await api('/api/agent', {action:'stage', plan:id, project:$('relay-project').value,
            context:$('stage-context').value.trim()});
          await refresh();
          setTab('agent');
        } catch (e) {
          status.textContent = e.message;
          if (revision === version) start.disabled = false;
        }
      });
      actions.push(start);
      card.append(start);
    }
    if (stage.agent === 'codex') {
      const draft = button('Draft in Codex', async () => {
        try {
          const text = await brief();
          if (revision !== version) return;
          if ($('agent-prompt').value) {
            status.textContent = 'An existing draft is open. Clear it first or copy this brief.';
            return;
          }
          $('agent-prompt').value = text;
          setTab('agent');
        } catch (e) { status.textContent = e.message; }
      });
      actions.push(draft);
      card.append(draft);
    }
    card.append(el('p', 'Report a result after trying this stage'), feedback, status);
    return card;
  }

  async function build() {
    const version = ++revision;
    $('manual-copy').hidden = true;
    $('plan-status').textContent = 'Preparing preview…';
    for (const b of actions) b.disabled = true;
    try {
      const plan = await api('/api/plan', {kind: $('plan-kind').value, mode: $('plan-mode').value, overrides});
      if (version !== revision) return;
      $('plan-start').hidden = true;
      actions = [];
      $('plan-stages').replaceChildren(...plan.stages.map((s,i) => stageCard(plan.id, s, i, version)));
      $('plan-status').textContent = 'Copy a stage brief to use it in your own tool. Nothing is sent automatically.';
    } catch (e) {
      if (version === revision) $('plan-status').textContent = e.message;
    }
  }

  function resetPlan() {
    overrides = {};
    $('plan-start').hidden = false;
    $('plan-stages').replaceChildren();
    return build();
  }

  function openPlan(kind) {
    setTab('planner');
    $('plan-kind').value = kind;
    $('plan-mode').value = 'dynamic';
    return resetPlan();
  }
  $('stage-context').oninput = () => { $('manual-copy').hidden = true; };
  $('open-plan').onclick = () => openPlan('ci');
  $('plan-mode').onchange = $('plan-kind').onchange = resetPlan;
  $('build-plan').onclick = build;
  update();
  setInterval(() => { if (!document.hidden && !$('dashboard').hidden && !$('content').hidden) update(); }, 8000);
})();
