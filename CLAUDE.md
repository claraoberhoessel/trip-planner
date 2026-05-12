# Claude Code — Project Working Agreement

Project: `Trip Planner` | Trip Planner
Stack: `Python + HTML` (backend)

---

## Session Start Behavior

At the start of every session, read these files in order:

1. `.ai-layer/architecture/OVERVIEW.md` — system map (components, pipeline, relationships)
2. `.ai-layer/intent/invariants.md` — constraints that are never negotiable
3. `.ai-layer/state/system-state.md` — current phase, test status, what's in flight
4. `.ai-layer/state/initiative-log.md` — what the next initiative number is, what's been done

Then ask the user what they want to work on.

For deeper context, read on demand:
- `architecture/data-model.md` — database schema
- `architecture/ADR-*.md` — specific decision rationale
- `capability/CAP-*.md` — external contracts (API, CLI)
- `design/tokens.md`, `design/components/`, `design/DDR-*.md` — visual language and surface layout decisions (required reading for any UI work)
- `state/deployment.md` — env vars, config files, dependencies
- `state/tech-debt.md` — known debt and open items
- `intent/product_goals.md` — product vision
- `intent/principles.md` — design principles
- `intent/ux_principles.md` — UX direction for all developer-facing surfaces

Claude memory (`.claude/memory/`) is a read-ahead cache only. The `.ai-layer/` files are always authoritative.

---

## Architecture Rules (non-negotiable)

See `.ai-layer/intent/invariants.md` for the full invariant list.
See `.ai-layer/architecture/ADR-001-layering.md` for rationale.

1. **Three layers only: Controller → Service → Repo. No skipping.**
2. Every method that touches data takes `ctx: RequestContext` as its first argument.
3. Repos extend `AbstractCrudService` or `AbstractCompositeCrudService`. One table per repo.
4. Controllers: parse request (Zod) + call one service method + return response. No logic.
5. Services: all business logic. No Express types (`Request`, `Response`).
6. Repos implement `canRead / canCreate / canUpdate / canDelete` for row-level auth.
7. Infrastructure lookups with no user context use `SYSTEM_CTX` (empty roles array).

---

## Initiative Workflow

An **initiative** is any change that affects observable behavior, an API surface, a schema, or an architectural decision. The ai-layer is the primary artifact — code is derived from it. Every decision is captured in the ai-layer before it's implemented in code.

**Next initiative number** = read `.ai-layer/state/initiative-log.md`, take max N + 1.
All artifacts for initiative N share that number: `PLAN-N`, `WI-N`, `REV-N`, `ADR-N` (if architecture changes), `DDR-N` (if a UI surface is introduced or reworked).

### Change Tiers

Not every change needs the same ceremony. The tier determines which artifacts are required:

| Tier | When | Artifacts | Example |
|---|---|---|---|
| **Architecture** | New component, new pattern, structural decision | ADR + PLAN + WI + REV + CAP update + DDR if UI surface | Add CurationWorker, redesign ProactiveGate |
| **Behavior** | Feature change, endpoint addition, config change | PLAN + WI + REV + CAP update if API changes + DDR if new/reworked UI surface | Wire purpose-built context, add usage endpoint |
| **Fix** | Bug fix, threshold tweak, state correction (< 3 files) | Initiative log entry only (inline description) | Fix vault mirror bug, correct stale state file |

Even Fix-tier changes get logged in the initiative log. The log entry IS the artifact — one line with the decision and outcome. The ai-layer always reflects what happened.

### Stage 0 — Trigger
User describes a goal. Determine the tier. Announce: `Initiative N: <slug>`. Write a one-line entry to `.ai-layer/state/initiative-log.md` with status `PLANNED` immediately — this ensures the initiative survives conversation loss.

### Stage 1 — Explore (plan mode)
Enter plan mode. Spawn **Explore sub-agent** to read relevant `src/` files and `.ai-layer/` artifacts. Check `state/tech-debt.md` for related items. Produce structured findings in the conversation. No source files written.

### Stage 2 — Plan (plan mode)
Write artifacts to disk immediately with `Status: DRAFT`:
- **ADR-N-slug.md** in `.ai-layer/architecture/` — if architecture is affected
- **DDR-N-slug.md** in `.ai-layer/design/` — if a UI surface is introduced or reworked
- **PLAN-N-slug.md** in `.ai-layer/plans/` — always

For UI initiatives, the PLAN must list **Design inputs** alongside its ADR and CAP references:
```
## Inputs
- ADR-NNN — architectural foundation
- CAP-NNN — endpoint/data contract
- DDR-NNN — layout and interaction
- design/tokens.md, design/components/<list>.md — visual vocabulary
```
If a UI initiative has no DDR, Phase 1 of the PLAN should be writing one (or explicitly noting why none is needed). The DDR threshold is **paradigm or interaction-model change**, not LOC count: a single-field swap that introduces a new interaction pattern (e.g. swapping a date picker for a Net-X numeric spinner, or replacing a typeahead with a tree picker) needs a DDR even if the diff is small. Skip the DDR only when the change is purely a CRUD addition that reuses an existing surface's components and interaction model unchanged (adding a new column to an existing list, exposing an existing entity through an existing form pattern, etc.). When in doubt, write the DDR — future Claude sessions need to know *why* the interaction looks the way it does, and "small change" is not a reason to leave that on the floor.

**Pre-flight review:** Before presenting draft artifacts to the user, spawn a **review sub-agent** to check them against `invariants.md`, existing ADRs, relevant CAPs, relevant DDRs, and `data-model.md`. The reviewer checks for: invariant violations, conflicts with existing decisions, missing scope items, unrealistic implementation steps, DDR compliance for UI work. Incorporate the reviewer's feedback and correct any issues in the draft. The user should always receive a reviewed, corrected plan — not a first pass.

**Artifacts are always persisted before asking for feedback.** Conversation context is volatile — plans that exist only in chat history are lost when the session ends. Draft artifacts on disk survive across sessions and can be resumed by a fresh Claude instance.

Present the reviewed plan to the user for approval. On approval: update status to `APPROVED`, exit plan mode. On rejection: revise based on feedback, re-save as `DRAFT`, re-run pre-flight review. **Plan mode exit = promotion gate.**

### Stage 3 — Build (normal mode)
Write `WI-N-slug.md` to `.ai-layer/workitems/` with tasks pre-populated as unchecked. Update WI checkboxes as tasks complete. Use `## Build Notes` in the WI file to capture implementation decisions, surprises, and deferred rationale as they happen — these survive session loss.

When implementing or modifying a developer-facing UI surface:
1. Read `intent/ux_principles.md` — cross-cutting UX direction that applies to all surfaces and overrides surface-specific PLANs if they conflict.
2. Read relevant DDRs, tokens, and components from `design/`. Treat these as inputs of equal weight to ADRs and CAPs. If a DDR exists for the surface being built, the implementation must satisfy it.
3. Reference, don't redefine — map token names to specific values via the codebase's theme file. Follow DDR component composition exactly; don't substitute or fold components.
4. Do not create mockups or images as design artifacts (UX Principle #9). Decisions are described in text.

If the initiative changes:
- DB schema or env vars → update `architecture/data-model.md` and/or `state/deployment.md`
- An API surface → update the relevant `capability/CAP-*.md`
- A UI surface's visual vocabulary → update `design/tokens.md` or the relevant `design/components/*.md`
- Config contracts → update `state/deployment.md`

### Stage 4 — Review (normal mode)
Spawn **Reviewer sub-agent** (read-only). Reads: PLAN-N, ADR-N (if any), DDR-N (if any), all files touched, `invariants.md`, relevant CAPs. Writes `REV-N-slug.md` to `.ai-layer/reviews/`.

The reviewer must verify:
- Source code matches plan
- Invariants are respected (with file:line evidence)
- State files are accurate (not just "updated" but "correct")
- CAPs are current if API changed
- `data-model.md` is current if schema changed
- `deployment.md` is current if env/config changed
- **DDR compliance** (for UI initiatives): implementation matches the relevant DDR's component composition and uses the tokens and components named therein. This is a structural match, not a pixel match — if the DDR says "three panes plus a timeline," a sidebar layout fails regardless of aesthetics. If a DDR proved impractical during build, a SUPERSEDED DDR must exist (not a silent deviation).

### Stage 5 — Close (normal mode)
Update `.ai-layer/state/initiative-log.md` — mark complete.
Update `.ai-layer/state/system-state.md` — update phase, test count.
Move relevant REV-N open items to `state/tech-debt.md`.
Optionally update `.claude/memory/` cache files if they exist.

### Resuming interrupted initiatives
If a PLAN or ADR exists on disk with `Status: DRAFT` or `PLANNED` in the initiative log, a new session can pick it up: read the draft, present it to the user, and continue from where the previous session left off.

### Backlog shortcut
If the user asks to work on something already in a WI file, read that WI, skip Stages 1–2, and ask: "Should I build this now or revisit the plan first?"

---

## Artifact Templates

All live in `.ai-layer/` with format `<TYPE>-<NNN>-<kebab-slug>.md`.

### PLAN-N-slug.md
```
# Plan: <Title>
Initiative: N | Slug: <slug> | Status: DRAFT / APPROVED / COMPLETE
Date: YYYY-MM-DD | ADR: ADR-N-<slug>.md or none

## Context
## Scope
## Implementation Steps
- [ ] Step 1 — files: src/...
## Open Questions
## Risks
```

### ADR-N-slug.md
```
# ADR-N: <Title>
Status: PROPOSED / ACCEPTED / SUPERSEDED
Date: YYYY-MM-DD | Initiative: N (PLAN-N-<slug>.md)

## Context
## Decision
## Consequences
### Positive / Negative / Neutral
## Alternatives Considered
```

### DDR-N-slug.md
```
# DDR-N: <Title>
Status: PROPOSED / ACCEPTED / SUPERSEDED
Date: YYYY-MM-DD | Initiative: N (<slug>)

## Surface
<Which UI surface this applies to>
## Context
## Decision
## Consequences
### Positive / Negative / Neutral
## Alternatives Considered
## Related
<ADRs, CAPs, other DDRs, token/component references>
```

DDRs follow the same shape as ADRs but the subject is layout, interaction model, and surface-specific behavior rather than data flow or process topology. DDRs reference tokens and components by name; they do not re-specify visual decisions inline.

### CAP-NNN-slug.md
```
# Capability: <Feature Name>
Status: DRAFT / STABLE / DEPRECATED
Date: YYYY-MM-DD | ADR: ADR-N-<slug>.md or none

## What It Does
## Endpoints
## Request / Response Contracts
## Auth Requirements
## Constraints & Edge Cases
## Dependencies (services, tables, external)
```

### WI-N-slug.md
```
# Work Items: <Initiative Title>
Initiative: N | Slug: <slug> | Plan: PLAN-N-<slug>.md | Date: YYYY-MM-DD

## Tasks
- [ ] Task 1 (src/file.ts)
## Build Notes
(Implementation decisions, surprises, deferred rationale — captured during build)
## Completed
## Deferred
```

### REV-N-slug.md
```
# Review: <Initiative Title>
Initiative: N | Slug: <slug> | Plan: PLAN-N-<slug>.md | Date: YYYY-MM-DD
Reviewer: Claude (Reviewer sub-agent)

## What Was Built
## Deviations from Plan
## Invariant & Security Check
## Open Items
## New Debt Identified
## Deployment Notes
```

---

## .ai-layer Structure

```
.ai-layer/
  intent/                          # WHY — purpose and constraints
    product_goals.md                 # what the system is for
    invariants.md                    # non-negotiable constraints
    principles.md                    # design principles guiding decisions
    ux_principles.md                 # UX direction for all developer-facing surfaces

  architecture/                    # HOW — structural decisions
    OVERVIEW.md                      # system map (components, pipeline, relationships)
    data-model.md                    # database schema (tables, columns, indexes)
    ADR-NNN-slug.md                  # point-in-time decisions with rationale

  design/                          # HOW IT LOOKS — visual language and surface specs
    README.md                        # design layer conventions
    tokens.md                        # semantic visual vocabulary (colors, type, shapes, motion, sizes)
    DDR-NNN-slug.md                  # layout and interaction decisions for specific surfaces
    DDR-template.md                  # template for new DDRs
    components/                      # reusable widget specifications
      README.md                      # component authoring conventions
      <component-name>.md            # one file per domain-concept widget

  capability/                      # WHAT — external contracts
    CAP-NNN-slug.md                  # API, CLI, config contracts

  state/                           # WHERE WE ARE — current reality
    system-state.md                  # phase, test count, what's in flight
    initiative-log.md                # full initiative history
    tech-debt.md                     # aggregated debt from reviews
    deployment.md                    # env vars, config files, dependencies

  plans/                           # PLAN-NNN-slug.md
  workitems/                       # WI-NNN-slug.md
  reviews/                         # REV-NNN-slug.md
```

## Rebuilding From `.ai-layer/` Alone

A fresh Claude instance (or developer) should be able to reconstruct a functionally equivalent system using only `.ai-layer/`. The required layers:

| Layer | What it answers | File(s) |
|---|---|---|
| Intent | Why does this exist? What's non-negotiable? | `intent/product_goals.md`, `intent/invariants.md`, `intent/principles.md`, `intent/ux_principles.md` |
| Architecture | How is it structured? What was decided? | `architecture/OVERVIEW.md`, `architecture/data-model.md`, `architecture/ADR-*.md` |
| Design | How does it look and behave? | `design/tokens.md`, `design/components/*.md`, `design/DDR-*.md` |
| Capability | What does it expose externally? | `capability/CAP-*.md` |
| State | Where are we now? | `state/system-state.md`, `state/initiative-log.md`, `state/tech-debt.md`, `state/deployment.md` |
| Build history | What happened? | `plans/PLAN-*.md`, `workitems/WI-*.md`, `reviews/REV-*.md` |

Keep these files current. When an initiative changes the system, update the relevant layer files as part of Stage 3 (not after).
