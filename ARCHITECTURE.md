# Architecture and design decisions

## Problem

Small manufacturers lack time and staff to convert fragmented evidence into an effective quality management system. Searching documents is useful, but certification preparation also requires knowing what records disagree, what process is affected, who should act, and whether corrective work has been independently reviewed.

## Solution: an evidence-linked quality management digital twin

The "twin" is a graph model of company records and relationships, not a physical simulation of equipment. It connects exact business identifiers, makes uncertainty visible, and enables constrained what-if planning. A person—not the app—makes the quality judgment.

```mermaid
flowchart TD
 A[Private ZIP + new files] --> B[Native parsers and file inventory]
 W[Public website] --> C[Timestamped marketing claims]
 B --> D[Source blocks / pages / rows]
 D --> E[Header-driven rule checks]
 D --> F[Entity/relationship extraction]
 C --> E
 D --> G[Optional Spur vision / fact extraction]
 G --> H[Unverified source-linked candidates]
 E --> I[Findings and 29 preparation topics]
 F --> J[Graph impact traversal]
 I --> K[Constrained action-group optimizer]
 I --> L[Human review / evidence approval]
 K --> L
 H --> L
 L --> M[SQLite workflow state and history]
 J --> N[Browser UI]
 M --> N
```

## Modules

| File | Purpose |
|---|---|
| `engine.py` | Original v0.1 parser foundation, SHA-256 deduplication, header-driven table checks, original source locations, scan flags. |
| `intelligence.py` | Extended rule checks, 29-topic ISO catalog, exact-ID graph, bounded breadth-first traversal, public claim comparisons, reusable candidate crosswalks, finite-budget optimizer. |
| `integrations.py` | Optional Spur chat/vision/fact extraction, explicit quote validation, fixed-domain web ingestion with direct fallback. |
| `app.py` | FastAPI routes, signed role sessions, SQLite persistence, imports, review state, audit events and private report export. |
| `static/index.html` | Dependency-free HTML/CSS/JavaScript, interactive graph SVG, dialogs, tables and workflow controls. |
| `process_scans.py` | Opt-in resumable batch processing of candidate scans. |
| `benchmark.py` | Reproducibility test, including an ablated memo and renamed input tables. |
| `test_engine.py`, `test_v1.py`, `browser_test.py` | Regression, integration and browser smoke tests. |

The app uses a modular monolith and SQLite rather than requiring multiple infrastructure services. No Node.js build, separate vector database or proprietary graph DB is needed. That reduces setup risk during the hackathon. A larger production system could move persistent entities and assessments into PostgreSQL, add a versioned graph storage layer and expose selected entities through a headless CMS or MCP. The current version rebuilds the native graph in memory from the supplied archive and imported records; the review/vision/website/import state is persistent.

## Evidence model

- A document has a stable path-derived ID, SHA-256 hash, processing status, native content blocks and original archive path. Exact duplicates are recorded rather than interpreted as separate evidence.
- An evidence pointer contains document ID, name, source location, and a bounded excerpt. A spreadsheet reference identifies its sheet and row; native PDF pages and DOCX paragraphs/tables have locators.
- The app recognizes source table schemas by column labels, not the key dataset filenames. Some supplemental rules use text or filename markers such as `DRAFT`; those are heuristics and require review. Some PDF pages contain only a footer plus an embedded scan, so they are flagged even if a little native text exists.
- Every deterministic finding has a check category, subject, ISO topic, severity, evidence list, suggested next action and fingerprint. Duplicate finding IDs merge evidence.
- Website content is a separate `source_type=website`, not proof of practice. The app compares calibration, audit-review and laser-capacity claims when relevant source text is present. Old and new calibration records with conflicting dates produce an additional candidate; the app does not simply prefer a newly uploaded document.
- AI transcription and extraction candidates carry provenance and review status. Model-supplied citations are not blindly accepted: the quoted substring must be found in the exact supplied block. This does not prove that a fact is accurately interpreted. For text assistance, citations remain candidate retrieval references and need human verification.

## Deterministic reasoning

Examples: compare due dates to the selected date; compare supplier codes in purchases with approved-list records; compare current drawing revision against ERP export; inspect audit completion and report-reference fields; identify training matrix entries, open NCRs and incomplete corrective actions; compare scope claims with actual design-source entries; detect draft procedures and stale objectives.

All rules are intentionally conservative. A missing record is a candidate gap, not proof of nonconformance. The 29-topic map is not the full ISO standard and is not a certified compliance model. The map separates located evidence, partial evidence and unassessed topics from reviewed decisions. No universal readiness percentage is calculated.

## Quality graph

Nodes represent exact identifiers: instrument, equipment, product, production lot, purchase order, supplier, component, NCR, complaint, corrective action, or finding. Edges distinguish relations such as `used_for_or_on`, `ordered_component`, `bom_component`, `recorded_against`, or `investigation_mentions_instrument` and carry source evidence. Document-level associations and possible associations are explicitly labelled; shared identifiers do not establish cause. The graph excludes finding nodes when traversing potential exposure to avoid using review artifacts as physical relationships. Breadth-first search is bounded by depth and 80 nodes; the visual graph displays up to 38 nodes while its table displays traversed links.

The complaint-to-instrument connection is particularly useful: the investigation notes mention the exact instrument alias, which is resolved against the calibration register. The link is a possible association. The customer failure cannot be attributed to calibration alone without investigation.

## Optimization

For candidate action groups `i`, choose binary variables `x_i`:

- Maximize `sum(weight_i * severity_adjusted_finding_count_i * x_i)`.
- Subject to `sum(cost_i * x_i) <= budget` and `sum(hours_i * x_i) <= staff_hours`.
- For dependency `i -> j`, require `x_i <= x_j` when both groups have active gaps.

Enumerate the finite set of group subsets; at most 16 modeled groups, then sort the selected group actions topologically by prerequisites. Tie-break by lower cost and then lower effort. This is an exact optimizer for the simplified action-group model, not a claim that the plan is globally optimal for a real factory. Weight and cost defaults are explicitly illustrative and costs/hours are editable. Risk weights are heuristic, not calibrated probabilities. The dependencies are design assumptions that a quality professional should review. The planner excludes findings marked closed by a reviewer and does not claim that projected work has been completed.

## Human-in-the-loop

Source archive is read-only. Private evidence imports create an internal combined ZIP, and the app retains original content. The database persists submitted evidence, reviewer decisions, latest successful public snapshot per URL, unverified vision transcriptions and extracted fact candidates. Review fingerprints invalidate outdated approvals when assessment content changes. The reviewer may close a candidate after checking evidence, but original findings remain visible as historical/current rule output. Clause review is a separate decision. The event log is useful for the demo, not legally tamper-evident.

## Security and limitations

Single workspace, two role credentials, signed expiring cookies, same-site and origin checks, basic throttling, no-store, server-side API keys, restricted HR file excluded, size-limited private imports. The original and derived records are intentionally not bundled. No enterprise security certification, formal security audit, production monitoring, user directory, encrypted database or multi-tenant access control is implemented. The app must remain access-controlled and on authorized infrastructure.

The local parser inventories all 191 files; 42 are flagged for human/vision review. The optional provider calls require local credentials and authorization; live provider, full scan extraction accuracy, multilingual vision accuracy, Docker and deployment have not been verified here. Evidence blocks are truncated for practical limits. WebRouter may require adaptation to a changed provider shape. See validation results and run the local tests before relying on the demo.
