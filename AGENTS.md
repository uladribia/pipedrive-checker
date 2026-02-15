# AGENTS.md

## Purpose
Rules for coding agents working in this repository.

## Workflow
1. Understand the request and impacted files.
2. Propose a brief plan for non-trivial work.
3. Implement the smallest correct change.
4. Add/update tests for behavior changes.
5. Update docs when behavior changes.
6. Run validation (`scripts/validate.sh`) and fix until green.
7. Create a commit with a clear, descriptive message.
8. Summarize what changed and why.

## Mandatory Validation (Hard Rule)
After **any code change**, run:

- `scripts/validate.sh`

The task is **not done** unless this script passes.

- Do not skip it.
- Do not claim completion on failure.
- If it fails, fix root causes and rerun.

## Debugging
Use application logs to debug runtime issues.

- Log file: `logs/pipedrive_checker.log`
- Rotation policy keeps total log storage under 1MB.
- Do not commit log files.

## Commit Discipline (Hard Rule)
After each completed code change, create a commit with a clear message.

- Use descriptive, scoped messages (e.g., `feat(cli): add late-stage funnel checks`).
- Avoid vague messages like `fix stuff` or `updates`.

## Done Criteria
A task is done only when:
- requested behavior is implemented,
- tests are updated and passing,
- `scripts/validate.sh` passes after the latest change,
- relevant documentation is updated,
- a clear commit has been created.
