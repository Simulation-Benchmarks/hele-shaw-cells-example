// Execute the real catalog renderers without a browser or network.
// Layout/focus still require browser verification; this checks content wiring.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const site = path.resolve(__dirname, '..');
const model = JSON.parse(fs.readFileSync(path.join(site, 'data/model.json'), 'utf8'));
const app = fs.readFileSync(path.join(site, 'app.js'), 'utf8');
const pages = Object.create(null);
const context = {
  m: model,
  workflows: new Map(model.workflows.map(w => [w.slug, w])),
  graphs: Object.fromEntries(model.workflows.map(w => [w.graphKey, {}])),
  esc: s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])),
  legendMarkup: () => '',
  $: id => pages[id] ||= {innerHTML: '', querySelectorAll: () => []},
};
vm.createContext(context);
const start = app.indexOf('function buildCatalog()');
const end = app.indexOf('function render()', start);
assert.ok(start > 0 && end > start);
vm.runInContext(app.slice(start, end) + '\nbuildCatalog(); buildUseCases();', context);
const workflowPage = pages['workflow-page'].innerHTML;
const useCasePage = pages['use-cases-page'].innerHTML;
assert.equal((workflowPage.match(/class="workflow-section"/g) || []).length, 4);
assert.equal((useCasePage.match(/class="service-entry"/g) || []).length, 3);
for (const workflow of model.workflows) {
  assert.ok(workflowPage.includes(`id="workflow-${workflow.slug}"`));
  assert.ok(workflowPage.includes(context.esc(workflow.start)));
  assert.ok(workflowPage.includes(context.esc(workflow.outcome)));
  assert.ok(useCasePage.includes(context.esc(workflow.question)));
  assert.ok(useCasePage.includes(`#workflow-${workflow.slug}`));
  assert.equal(workflow.artifacts.length, workflow.slug === 'scaling-simulation' ? 7 : 1);
  assert.ok(workflowPage.includes(`href="${workflow.archetype.url}"`));
  assert.ok(workflowPage.includes(`src="${workflow.archetype.image}"`));
  assert.ok(fs.existsSync(path.join(site, workflow.archetype.image)));
  for (const artifact of workflow.artifacts) {
    assert.ok(workflow.entities.includes(artifact.id));
    assert.ok(workflowPage.includes(`id="artifacts-${workflow.slug}"`));
    assert.ok(workflowPage.includes(context.esc(artifact.label)));
    assert.ok(workflowPage.includes(`<code>${artifact.type}</code>`));
    if (workflow.slug === 'scaling-simulation') {
      assert.ok(fs.existsSync(path.join(site, artifact.url)));
      assert.ok(workflowPage.includes(`href="${artifact.url}"`));
    }
  }
}
assert.ok(workflowPage.includes('data/lifecycle/hele-shaw-recorded-results.zip'));
const radarDeposit = JSON.parse(fs.readFileSync(path.join(site, 'data/lifecycle/radar-deposit-status.json'), 'utf8'));
assert.ok(workflowPage.includes(`href="${radarDeposit.datasetUrl}"`));
assert.ok(workflowPage.includes('Open our RADAR dataset'));
assert.ok(useCasePage.includes(`href="${radarDeposit.datasetUrl}"`));
assert.ok(useCasePage.includes('Open notebook in NFDI4Ing JupyterLab'));
assert.ok(!workflowPage.includes('undefined'));
assert.ok(!useCasePage.includes('undefined'));
console.log('Catalog rendering passed: four workflows, three service use cases and one local use case, actions and evidence labels.');
