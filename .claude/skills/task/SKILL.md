---
name: task
description: Execute a work request from inbox/<folder>/ or context/projects/<folder>/, move completed/active bundles into context/projects/, and save a checked result and continuation README.
argument-hint: "<folder or task name>"
---

# Execute or continue a folder task

1. Read the root `AGENTS.md`/`CLAUDE.md` contract. Resolve the workspace using
   `.yar-root` or an explicit `YAR_ROOT`; stay inside the selected workspace.
2. Locate the work folder named in the request:
   - **If starting from `inbox/<name>/`:** choose the destination in
     `context/projects/<name>/` (or an existing matching project folder if the
     request belongs to an ongoing project). Check for file collisions first,
     then move the original bundle intact (preserving nested subfolders, original
     filenames and byte contents) into `context/projects/<name>/` so `inbox/`
     stays clean.
   - **If continuing an existing folder in `context/projects/<name>/`:** read its
     `README.md` and linked current result before loading relevant sources.
   - **If starting from a conversation without files:** create
     `context/projects/<name>/` directly (no task form required).
   - Don't copy materials from an explicitly named external project folder merely
     to fit this layout.
3. Determine the requested deliverable, audience, conditions and completion
   criteria from the conversation and materials. Ask only for information that
   changes the outcome. Don't execute an arbitrary task just because files exist.
4. Inventory related inputs recursively. Open each necessary primary source;
   preserve filenames, subfolders and original contents. If a format is unreadable,
   report that gap and complete independent work using the readable sources.
5. Work through the request to a concrete artifact. Check facts and calculations
   against sources with units, time periods and conditions. Distinguish proposals
   from decisions; do not invent personal episodes or missing evidence.
6. Save a dated Markdown working result in the project folder (`YY-MM-DD_HHMM_Topic.md`
   using current local time). Produce other requested formats using available
   tools and check the artifact. Keep previous versions.
7. Create/update `README.md` in that folder: goal, criteria, actual status/date,
   current result link, missing information, next step, and a link to a relevant
   open action in `context/todo/todo.md` if needed. Don't claim a prepared
   artifact was sent or accepted.
8. Link ongoing actions to `context/todo/todo.md` without semantic duplicates.
   Record only the owner's actual commitments and confirmed dates. A finished
   one-turn request does not require an open item. Put meeting-derived memory/closure
   candidates into the queues declared in `context/todo/review/queues.json`.
9. Return the result and clickable file link. When asked to continue later, begin
   from this `README.md` and necessary sources. Finished folders that are no longer
   active can be moved to `context/projects/archive/` when requested.

Optional helper to create a project folder and initial pointer:
`python3 system/scripts/yar_workspace.py task "<name>" --goal "<request>"`.
Resolve this script from the workspace root; never from a guessed home path.
