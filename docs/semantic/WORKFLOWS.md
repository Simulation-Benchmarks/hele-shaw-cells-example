# Adding and updating workflows

## Source revisions

`tools/build_model.py` distinguishes the historical scientific evidence (`REV`)
from the documented implementation (`IMPLEMENTATION_REV`). `revision_for(path)`
selects the implementation revision for `IMPLEMENTATION_PATHS`, and the historic
revision for the remaining scientific source inventory. Read bytes, source URLs,
hashes and file metadata must use the same selected revision.

Commit implementation files before advancing `IMPLEMENTATION_REV` to that commit.
Then rebuild the site in a follow-up change. Do not change the historic evidence
revision merely because a new file does not exist there. The existing policy is
also documented in `VERIFICATION.md`, section “Scaling workflow integration”.

## Register the workflow

[`workflow-registry.json`](workflow-registry.json) is the source of truth for
workflow membership, display order, titles, summaries, evidence caveats, personas,
questions, inputs, outcomes, handover and archetype/service assignments. Its
`archetypes` list also owns the carousel order, descriptions, official URLs and
image credits. Array order controls display order; there is no separate UI list.

1. Add an entry to `workflows` in the registry. Copy the field structure of an
   existing entry, choose a unique, stable `slug`, set `archetype` to an ID from
   `archetypes`, and set `serviceId` to a registered service ID or `null` for a
   local workflow. `archetypeMapping` explains the project assignment.
2. Define its semantic plan in a module under `tools/` and integrate it into
   `build_model.py`. Call `workflow(slug, stages, anchor, actions, preview=...)`;
   metadata is loaded from the registry. Provide five stages, stable entity IDs,
   evidence, executable actions, artifacts and a `semanticId`.
3. Give the plan `prov:Plan` / `hs:WorkflowPlan` types. Planned process concepts
   remain distinct from actual `m4i:ProcessingStep` execution records. Use the
   pinned ontology for method, tool and numerical-variable types.
4. Link each step to its concrete input or expected output files. Put file
   entities in the appropriate diagram stage and reuse the canonical edges.
   Each visible entity must belong to exactly one stage and have a connection.
5. Add artifact cards with an existing URL, description, type and status. A
   local path must be copied into `_site`; a GitHub URL must point to a revision
   that already contains the file. A URI identifies an entity; it does not prove
   that an output was produced.
6. Rebuild. The catalog, archetype filter, service membership and RDF plan metadata
   consume the same registry. The build rejects duplicate slugs, missing/extra
   builders, unknown archetype/service IDs and metadata overridden by a builder.
   Do not edit generated `data/model.*`, RDF or graph files directly.

To move an existing workflow, change only its `archetype` and `archetypeMapping`
in the registry and rebuild. To rename or reorder it, edit its title or position
there. The three current service workflows belong to Betty; scaling belongs to
Doris. Alex is available but has no registered workflow yet. Empty archetypes
remain selectable and show an explicit empty state.

Workflow steps, source revisions, evidence and artifact relationships remain in
the semantic builders: the registry does not replace executable scientific code
or declare a run successful. New semantic behavior still needs a builder; no
per-workflow edits to HTML, JavaScript or carousel filters are required. Archetype
images and official references are credited in `ATTRIBUTION.md`.

## Local placeholders and completed artifacts

`data/scaling/` contains editable placeholders for all five scaling steps.
JSON has no measurement rows, CSV only a header. The YAML files document planned
inputs and are not executable configuration consumed by the runner. Do not
present these files as evidence of a completed simulation.

The site publishes these current files separately from pinned historic sources:
`evidenceScope=current-workflow-draft`, `revision=null`, and a checksum of the
actual bytes. `primaryFileUrl` makes a process node open its first file directly;
artifact nodes/cards open the individual files. Semantic exploration remains
available through the workflow/model links.

After executing on Linux, complete the runtime, input, provenance and validation
records; archive logs and replace both summary files with actual runner outputs.
Only then update the corresponding evidence status and record the real run.
Current placeholder validation intentionally rejects relabelling without an
explicit change to the evidence model and its tests.

## Build and check

From the repository root, with the documentation dependencies and Graphviz:

```bash
python docs/semantic/tools/build_site.py --output-dir _site
python -m unittest discover -s docs/semantic/tests -p 'test_*.py'
node docs/semantic/tests/test_catalog.cjs
```

Check the browser too: `#archetypes`, `#archetypes/betty`, `#archetypes/doris`,
carousel arrows and keyboard navigation, empty states, file links, diagrams and
small-screen layout. The static-site build never executes OpenFOAM. A green
documentation test is not a successful solver run. PRs provide preview artifacts;
only a main-branch deployment updates public GitHub Pages.
