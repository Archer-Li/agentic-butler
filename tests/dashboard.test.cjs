const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const web = name => fs.readFileSync(path.join(__dirname, '../src/proactive_coding_orchestrator/web', name), 'utf8');

function el(tag, textContent = '', className = '') {
  return { tag, textContent, className, children: [], value: '',
    replaceChildren(...nodes) { this.children = nodes; },
    append(...nodes) { this.children.push(...nodes); }
  };
}
const fields = new Map([...web('index.html').matchAll(/ id="([^"]+)"/g)].map(m => [m[1], el('div')]));
const $ = key => fields.get(key);
const flatten = node => [node, ...node.children.flatMap(flatten)];
const find = (id, text) => flatten($(id)).find(node => node.textContent === text);
const calls = [];
let copied, tab;
const state = {
  brief: 'One open item',
  tasks: [{title:'<img src=x>', detail:'Failure', kind:'ci', target:'ci', priority:'High'}],
  sessions: [{label:'Review', status:'idle', detail:'Recent event', target:'agent'}],
  agents: [{id:'codex', label:'Codex', installed:true}], outcomes: []
};
async function api(url, data) {
  calls.push([url, JSON.parse(JSON.stringify(data || null))]);
  if (url === '/api/dashboard') return state;
  if (url === '/api/agent') return {status:'pending'};
  if (url === '/api/plan' && data.overrides.review?.model === '!') throw Error('Invalid model');
  if (url === '/api/plan') return {id:'p1', stages:[
    {id:'review', label:'Check', agent:'codex', effort:'medium', model:'default', reason:'Available'}
  ]};
  if (url === '/api/handoff') return {text:'Read only'};
  if (url === '/api/outcome') return {ok:true};
  throw Error('Unexpected endpoint ' + url);
}
const tick = () => new Promise(resolve => setImmediate(resolve));
(async () => {
  assert.match(web('index.html'), /src="\/dashboard.js"/);
  assert.match(web('index.html'), /id="plan-start"/);
  $('plan-kind').value = 'ci';
  $('plan-mode').value = 'dynamic';
  vm.runInNewContext(web('dashboard.js'), {
    $, el, api, refresh: async () => {}, setTab(name) { tab = name; }, document:{}, setInterval() {},
    navigator:{clipboard:{async writeText(text) { copied = text; }}}
  });
  await tick();
  assert.deepEqual(calls, [['/api/dashboard', null]]);
  assert.ok(find('ranked-tasks','<img src=x>'));
  find('monitor-list','Open').onclick();
  assert.equal(tab, 'agent');
  await find('ranked-tasks','Plan').onclick();
  assert.equal(tab, 'planner');
  assert.equal($('plan-start').hidden, true);
  assert.deepEqual(calls.at(-1), ['/api/plan',{kind:'ci', mode:'dynamic', overrides:{}}]);
  await find('plan-stages','Copy brief').onclick();
  assert.equal(copied,'Read only');
  assert.deepEqual(calls.at(-1), ['/api/handoff',{id:'p1', stage:'review'}]);
  $('stage-context').value = 'Synthetic failure';
  await find('plan-stages','Draft in Codex').onclick();
  assert.equal(tab, 'agent');
  assert.match($('agent-prompt').value, /Read only.*Synthetic failure/s);
  $('agent-prompt').value = 'keep my draft';
  await find('plan-stages','Draft in Codex').onclick();
  assert.equal($('agent-prompt').value, 'keep my draft');
  $('relay-project').value = 'demo';
  await find('plan-stages','Prepare first stage').onclick();
  assert.deepEqual(calls.at(-1), ['/api/agent',{action:'stage',plan:'p1',project:'demo',context:'Synthetic failure'}]);
  await find('plan-stages','Worked').onclick();
  assert.ok(calls.some(([url,d]) => url === '/api/outcome' && d.id === 'p1' && d.stage === 'review' && d.success));
  $('plan-mode').value = 'custom';
  await $('plan-mode').onchange();
  const model = flatten($('plan-stages')).find(n => n.tag === 'input');
  model.value = 'demo-model';
  model.oninput();
  assert.ok(find('plan-stages','Copy brief').disabled);
  await $('build-plan').onclick();
  assert.equal(calls.at(-1)[1].overrides.review.model,'demo-model');
  const editor = flatten($('plan-stages')).find(n => n.tag === 'input');
  editor.value = '!';
  editor.oninput();
  await $('build-plan').onclick();
  assert.ok(flatten($('plan-stages')).includes(editor));
  assert.match($('plan-status').textContent, /Invalid model/);
  assert.ok(calls.every(([url]) => ['/api/dashboard','/api/plan','/api/handoff','/api/outcome','/api/agent'].includes(url)));
  console.log('PASS dashboard, safe rendering, panel navigation, custom stages, handoff and outcome reporting');
})().catch(e => { console.error(e); process.exitCode = 1; });
