# Verification

## Scaling workflow integration — 7 December 2026

The fourth workflow is now registered after the service-workflow projection,
with a local use case, five planned stages, explicit method/tool/quantity
entities, a guide and an expected summary artifact. No hosted service or
completed MPI execution is invented. M4I terms follow the pinned ontology;
planned steps remain separate from `m4i:ProcessingStep` execution records.

Historical scientific evidence remains pinned to `8ec1b34`; implementation
files and the scaling guide use the separate `IMPLEMENTATION_REV` in
`tools/build_model.py`. Every manifest record and source URL uses its own
revision, and the validator checks the corresponding Git bytes and hashes.
When changing implementation files, commit them first, then advance this pin
and regenerate the site in a follow-up commit. Do not advance the historical
evidence revision merely to make a new implementation file available.

Validated locally: full site build and 41 structural checks; 59 Python
documentation tests; JavaScript catalog rendering of four workflows and
three service use cases plus a local use case; four runner/real-Snakemake
contract tests (stub solver); scaling-summary checks. Historical notebook
outputs and the original draw.io source retain their verified hashes.

OpenFOAM/MPI and Apptainer execution are not verified by these checks. Docker's
daemon was unavailable locally. Browser preview could not reach the local
HTTP server (connection timeout), so visual/keyboard inspection is not claimed.
Before merging, execute the guide on the target Linux/HPC system, retain
1/2/4-process logs and summaries, and check serial/parallel numerical agreement.

## Workflow artifacts and Metadata4Ing review — 29 November 2026

The workflow projection previously selected the five stages without their
artifact outputs. All three workflows now include an end artifact in their
diagram plus an always-visible artifact link. The RADAR artifact opens the
supplied dataset record directly; its semantic neighborhood remains accessible
through a separate link. The report and Coscine expected dataset use the same
presentation, with Coscine's storage blocker retained.

Reviewed Metadata4Ing 1.5.0 (19 October 2026), including the official Turtle
serialization retained unchanged in `source/metadata4ing-1.5.0.ttl`. It defines
`m4i:ProcessingStep` as a subclass of `prov:Activity`; it reuses Croissant file
objects and DCAT datasets instead of declaring `m4i:ResearchArtifact`. The atlas
now explicitly types its lifecycle files as `cr:FileObject`, its dataset record
as `dcat:Dataset`, and records `dcat:landingPage`. Documented execution outputs
use the reused `obo:RO_0002234` relation. Plans remain `prov:Plan`, with local
expected input/output relations for planned stages. No publication execution
or DOI is inferred from the dataset link.

Tests compare all used M4I IRIs against the pinned ontology, verify end-artifact
nodes and source links, and reject artifacts mistyped as processing steps.
These are checks of this application profile, not certification of the full
ontology import closure or a claim that RADAR publication has completed.

Validation: 58 Python tests, the real JavaScript catalog renderers, 41 build
checks and the strict authored-UI audit pass. The original drawing and scientific
ZIP retain their checksums. Browser preview at the local development origin was
denied by the saved browser permission; no alternate browser or automation
surface was used. Runtime visual/keyboard verification is therefore not claimed.

## RADAR dataset link reported — 29 November 2026

The user reported using the generated XML and supplied
`https://radar4ing.scc.kit.edu/radar/de/dataset/rn142j3zkrm11gm6`.
The workflow action, RADAR service/use-case link, guide and RDF deposit now
point to that record. `data/lifecycle/radar-deposit-status.json` preserves the
user-reported evidence independently of the immutable scientific ZIP. Builds
retain that URL in the external package-status record.

The deposit is tracked as a draft, with `schema:url`; no dataset DOI, verified
file upload, curator review or publication is asserted. The URL may require
RADAR login and workspace access. Earlier local XML validation records and
the scientific archive remain unchanged.

Validation: the full site build passed 41 semantic checks, all 53 Python tests
passed, and the catalog renderer verified the dataset URL in both the workflow
and use-case output. The scientific ZIP retains its recorded SHA-256.

## RADAR XML import preparation — 29 November 2026

- The user-supplied `Metadata-Example.xml` is a RADAR 9.3 example containing
  illustrative identities, DOI, licence and funding. None of those values was
  copied into the Hele-Shaw metadata. `build_radar_xml.py` generates the separate
  XML import from the agreed publication metadata.
- Checked using lxml 6.1.1 and the official RADAR 9.3 XSD dependencies. The full
  schema reports the absent primary identifier. A second, explicitly modified
  in-memory schema makes only that requirement optional; all remaining fields,
  ordering, namespaces and controlled values pass. The report records schema
  hashes and the exact XML hash in `data/lifecycle/radar-xml-validation.json`.
  This is a draft check, not full schema conformance or server acceptance.
- RADAR's official API demo documents the missing-identifier validation result
  before DOI reservation or publication. The RDMO RADAR exporter also omits an
  unassigned identifier. Primary identifier and publication year remain omitted;
  no sample DOI or browser object ID is substituted. The software DOI is a
  related identifier only.
- The XML download and import guidance are published separately from the ZIP.
  The prepared 35-member archive is byte-identical to the frozen upload copy:
  SHA-256 `8033f8befb2e6304ba970e7ea9031dd955fee82d538261d124fd649bcec352ef`.
  Its enclosed worksheet reflects the earlier packaging state; the current
  workflow guide supersedes its statement that no XML is supplied.
- Live import, data upload and publication remain unverified. Browser assistant
  access remains blocked by the saved site permission; no alternate access
  mechanism was used.
- The complete site build passes 41 semantic checks; all 53 Python tests and
  the Node workflow/use-case rendering check pass. The original drawing and
  scientific archive checksums remain unchanged.

## RADAR publication metadata preparation — 29 November 2026

- Publication metadata is maintained in `radar-publication.json` and included
  in the rebuilt dataset as structured and readable form-entry worksheets.
  User-confirmed creators/rights holders, TU Clausthal publisher and CC BY 4.0
  dataset licensing are recorded separately from the original software licence.
- RADAR 9.3 documentation was checked for the required fields and controlled
  values. Dataset identifier and publication year are assigned by RADAR and
  remain empty locally. No fabricated identifier or import-ready XML is supplied.
  The production year describes dataset compilation, not an unknown solver date.
- The archive now has 35 members. Package checksums and original-notebook
  fidelity pass, as do all 51 Python tests, Node catalog rendering, 41 semantic
  build checks and the strict authored-UI audit.
- These checks establish package integrity and preparation only. Service-side
  metadata acceptance, upload and publication have not yet been verified.

## Coscine storage blocker — 29 November 2026

- Browser-observed login and project creation succeeded. The new project has
  0 GB of Web storage allocated; no storage resource or uploaded dataset exists.
- JARDS requires a PI with a PhD or equivalent qualification. The application
  was saved as a draft; qualification/title, institute and NFDI participation
  details remain unconfirmed. No application was submitted and no claim of
  PI ineligibility is made.
- The Coscine workflow displays this blocker in red with an explicit text label.
  Its service summary, planned-resource evidence status and guide agree. No
  project URL is represented as a storage resource PID.
- Full static build and 41 semantic checks pass. All 51 Python tests, the Node
  catalog check, JavaScript syntax and strict authored-UI audit pass.
- Live deployment exposed stale browser-cached model/style assets. Published
  atlas and guide HTML now version local CSS/JS URLs by their content hashes.
- The deployed workflow was inspected in the browser: the full blocker is
  visible in red beneath the Coscine workflow context. The first diagram-stage
  caption is kept concise to fit its existing three-line layout.

## Betty service workflows — 29 November 2026

- Three catalog workflows and three service use cases: Jupyter evaluation,
  Coscine handover and RADAR4ING publication. Each includes a persona, question,
  start, intended outcome, five stages and a mapping to the Betty presentation.
- Workflow plans, services and use cases are represented in RDF. The recorded
  Jupyter analysis is distinct from the original simulation run. Planned remote
  operations do not assert execution, a Coscine PID or a RADAR DOI.
- Static build: 41 semantic checks, SHACL, equivalent Turtle/JSON-LD, complete
  original diagram and 291 generated views. No simulation or upload executed.
- 51 Python tests cover evidence fidelity, local links, package checksums,
  profile validation and rejection of unsupported publication claims. The Node
  catalog test executes both real HTML renderers and checks all three workflows
  and use cases, their actions and evidence labels.
- The pilot ZIP contains 33 files with a checksum inventory. The original
  inspection notebook remains byte-identical to its recorded Hub verification.
  Missing values and recorded comparison outcomes are preserved.
- Authored UI sources pass the strict static audit. DESIGN.md retains the
  existing palette and typography; its workflow inventory now documents the
  three services and shared evidence states. JavaScript syntax checks pass.
- Browser access to the local preview was declined in this session. New desktop,
  narrow-viewport and keyboard visual checks were therefore not performed;
  historical browser checks below are not evidence for this update.
- Coscine upload and RADAR4ING deposit remain pending. The public guides and
  metadata worksheet describe the required service steps without fabricating
  remote identifiers or implying curator approval.
- Explicit UTF-8/LF serialization and POSIX manifest paths keep source hashes
  and portable packages consistent across Windows and Linux checkouts.

## Initial verification — 25 October 2026

- Static build succeeds without running notebooks, simulations or uploads.
- 30 semantic checks pass: 4,830 RDF triples, equivalent Turtle/JSON-LD, SHACL
  with negative cases, complete 112-vertex/100-edge diagram crosswalk, pinned
  source hashes, parameter bindings, workflow connectivity and 251 SVG views.
- Seven automated tests pass: saved-notebook fidelity and deliberate tampering
  cases, local assets, workflow actions and notebook section destinations.
- Saved evidence retains 15 code cells, 47 outputs, nine output figures and two
  tables; 36 equations render as local MathML. The original notebook is unchanged.
- Design-document validation and the strict UI audit pass with no errors or
  warnings; JavaScript syntax and Git whitespace checks pass.
- Browser checks cover the three tabs, service-to-workflow links, full-diagram
  and contextual return links, browser Back/refresh, keyboard search and clear,
  no-results feedback, Escape, visible focus, accessible SVG links, pointer and
  arrow-key panning, zoom and Fit.
- Desktop (1280 × 800) and narrow (390 × 844) layouts checked. Narrow documents
  have no horizontal page overflow; wide diagrams scroll within their regions,
  including by keyboard. Notebook section links clear the sticky header.
- Missing-data fixture displays an explanation and a direct RDF source link.
  Controls that depend on the dataset are disabled.
- Rendering assets have no external scripts or fonts. Direct `file://` testing
  was blocked by the browser URL policy; HTTP preview rendering was verified.
- `Validation.drawio` and its published copy have the same SHA-256:
  `182b574888e044685ed66d6505eed993ff3187d04fa58af9ade6e0c98b93f1ab`.

These checks validate the atlas representation and saved evidence. They do not
certify the scientific model or establish experimental validation, a new solver
run, a working project-specific Jupyter launch, or a successful ROHub upload.


## Exact original drawing follow-up — 2026-10-25

The main Semantic Model canvas now uses the official, unmodified draw.io 29.6.6
static renderer on the byte-identical original XML. All 112 vertices and 100
relationships render, including the configuration and dataset views and original
legend. Every original cell has a source, concept or relationship link.

The native SVG visual structure is compared before and after hyperlink injection
at runtime; browser inspection reported `visualUnchanged: true`, 212 rendered
cells and 212 linked cells (visual signature `fnv1a32:642050a5`). The original
SHA-256 remains `182b574888e044685ed66d6505eed993ff3187d04fa58af9ade6e0c98b93f1ab`.
The linked `.drawio` derivative normalizes losslessly to the original tree,
including labels, styles, geometry, nested waypoints, ordering and endpoints.

The build checks 30 semantic invariants plus the exact-drawing validator. All 22
unit tests pass, including 15 original-drawing and offline-renderer checks.
The official bundle hash/size and required local script order are checked. The
unused default remote MathJax startup is disabled; the source has `math="0"`.
Browser DOM inspection after a fresh reload found no remote rendering assets.

Browser verification covered desktop (1280×800) and mobile (390×844), complete
cell coverage, visual comparison before/after links, native label clicks and
keyboard Enter, uncertain relationship notes, the preserved original vs.
normalized `part of` direction, search and return to the original drawing,
zoom/Fit, Back/refresh, and all three tabs. No page horizontal overflow was found.
Workflow, service and saved-notebook content are unchanged. The original diagram
retains its exact labels; conceptual status is disclosed by the canvas note,
focus/hover descriptions and linked relationship details.

The strict UI audit reports no findings for the edited interface sources.
Generated data and unchanged third-party code are excluded from that UI scan.
Whitespace checks pass for authored changes; two upstream whitespace-only lines
in the official viewer are retained to preserve its verified byte-for-byte hash.


## Executable NFDI4Ing workflow — 2026-10-25

The inspection workflow now has five numbered notebook stages, linked to an
actual authenticated NFDI4Ing JupyterLab destination. Service use cases follow
FAIR4SD’s “Use the service to [user action]” formulation. The Jupyter case has a
direct notebook action, setup guide, workflow link and saved reading alternative.
All five workflow slugs remain available and build reproducibly.

A fresh repository clone was created in the authenticated service's persistent
work folder. The source notebook checksum matched the committed notebook before
execution. JupyterLab Run All Cells completed with prompts 1–5, no error outputs
and an Idle kernel. Python 3.13.11, NumPy 2.3.5, Pandas 2.3.3 and Matplotlib 3.10.8
were observed. No Docker, OpenFOAM, original-notebook execution or upload ran.
The inspection preserved nine missing measurements, reproduced all 21 recorded
comparison decisions, redisplayed six original images, and created one plot from
recorded scalar values. Runtime evidence and source identity are in
`jupyter-validation.json`; no account identifier or credential is published.

The public user-redirect URL and all five heading links were checked in the same
workspace and browser tab. The Hub may initially scroll a long section past its
heading in a narrow panel; the regression heading was verified with the notebook
expanded by collapsing the file browser. This behavior and the two-step Back
navigation through the Hub redirect are recorded in the setup/evidence files.
The site’s own section links, Back navigation and refresh were also checked.

The full static build passes 41 semantic checks plus original-drawing validation;
all 38 unit tests pass. The strict audit of authored interface sources reports no
findings. Desktop (1280×800) and mobile (390×844) checks show no page overflow;
workflow diagrams scroll locally and all seven inspection figures load. The
original drawing still renders all 212 elements with unchanged visual signature
`fnv1a32:642050a5`. FAIR4SD, the original diagram and the historic walkthrough
remain unchanged. Normal publication builds render saved outputs without
executing any notebook.
