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

1. Define the workflow in a module under `tools/` and integrate it into the final
   list in `build_model.py`, after the existing service workflows. Do not replace
   or silently drop workflows from that list. `scaling_workflow.py` is an example.
2. Provide five stages, stable entity IDs, descriptions, evidence statuses,
   persona, question, start, outcome, actions, handover and a `semanticId`.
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
6. Assign the archetype in `tools/archetypes.py`: the scaling workflow is Doris;
   the three existing workflows are Betty. Badges use official NFDI4ING images
   and link to the corresponding official page. See `ATTRIBUTION.md`.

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

Check the browser too: archetype badge, file links, diagram, model navigation and
small-screen layout. The static-site build never executes OpenFOAM. A green
documentation test is not a successful solver run. PRs provide preview artifacts;
only a main-branch deployment updates public GitHub Pages.
