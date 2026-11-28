# AI Workflow Rules

## Approach

Build Munimji incrementally against `MUNIMJI_PLAN.md` and these context files, optimising for one reliable end-to-end demo flow (see project-overview "Core User Flow"). Build the happy path with deterministic logic first, then layer AI on top with fallbacks.

## Scoping Rules

- Work on one feature unit at a time (data → backend services → MCP → agent/voice → mobile → web → e2e test).
- Prefer small, verifiable increments; run the backend smoke test after each backend change.
- Do not combine unrelated system boundaries in a single step.

## When to Split Work

Split an implementation step if it combines:

- Backend logic and UI changes
- Multiple unrelated API routes
- Behaviour not defined in the context files or MUNIMJI_PLAN.md

## Handling Missing Requirements

- Do not invent product behaviour beyond MUNIMJI_PLAN.md.
- Record ambiguities as open questions in `progress-tracker.md`.

## Protected Files

- `MUNIMJI_PLAN.md` (the pitch plan) — edit only when the user asks.
- Generated folders (`node_modules`, `.venv`, `.next`).

## Keeping Docs in Sync

Update the relevant context file whenever architecture, storage, conventions or scope change. Update `progress-tracker.md` after each meaningful change.

## Before Moving to the Next Unit

1. The unit works end to end within its scope (smoke test passes).
2. No invariant in `architecture.md` is violated.
