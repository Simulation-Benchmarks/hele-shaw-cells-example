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
  $: id => pages[id] ||= {innerHTML: '', querySelectorAll: () => [], setAttribute() {}},
};
vm.createContext(context);
const start = app.indexOf('function buildCatalog()');
const end = app.indexOf('function render()', start);
assert.ok(start > 0 && end > start);
vm.runInContext(app.slice(start, end) + '\nbuildCatalog(); buildUseCases();', context);
const workflowPage = pages['workflow-page'].innerHTML;
const useCasePage = pages['use-cases-page'].innerHTML;
assert.equal((workflowPage.match(/class="workflow-section"/g) || []).length, model.workflows.length);
assert.equal((useCasePage.match(/class="service-entry"/g) || []).length, model.services.length);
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
for (const [index, archetype] of model.archetypes.entries()) {
  vm.runInContext(`renderArchetype(${JSON.stringify(archetype.id)})`, context);
  assert.ok(pages['archetype-slide'].innerHTML.includes(`src="${archetype.image}"`));
  assert.ok(fs.existsSync(path.join(site, archetype.image)));
  assert.ok(pages['archetype-slide'].innerHTML.includes(`href="${archetype.url}"`));
  const matches = model.workflows.filter(w => w.archetype.id === archetype.id);
  const result = pages['archetype-workflows'].innerHTML;
  assert.equal((result.match(/class="archetype-workflow-card"/g) || []).length, matches.length);
  for (const w of model.workflows) assert.equal(result.includes(`#workflow-${w.slug}`), matches.includes(w));
  if (!matches.length) assert.ok(result.includes('No workflows registered'));
  assert.equal(pages['archetype-next'].href, '#archetypes/' + model.archetypes[(index + 1) % model.archetypes.length].id);
  assert.equal(pages['archetype-previous'].href, '#archetypes/' + model.archetypes[(index + model.archetypes.length - 1) % model.archetypes.length].id);
  assert.ok(!result.includes('undefined'));
}
vm.runInContext('renderArchetype("unknown")', context);
assert.ok(pages['archetype-slide'].innerHTML.includes(model.archetypes[0].name));
console.log('Catalog and archetype rendering passed: registry membership, filters, empty state, circular navigation, actions and evidence labels.');
