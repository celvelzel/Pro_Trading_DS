# ADR-0006: One canonical module identity per source file

- Status: Accepted; implemented at `5df4dc7`, the distribution republished at `6c5e156`, enforced by `tools/architecture/check_architecture.py`, `backend/tests/test_repository_contract.py` and `tools/ci/check_packaged_names.py`.
- Date: 2026-12-01
- Scope: Python import identity of the repository. Does not change any HTTP, queue, database or file format contract.
- Supersedes no accepted ADR. Additive to ADR-0001.

## Reproduced gap

The same source file could be loaded twice in one process under two different
dotted names, and the repository did both.

`lobster_quant/src/` was importable as `src.*` when the quant directory was on
the path and as `lobster_quant.src.*` when the repository root was on the path.
`backend/db/` was importable as `db.*` when the backend directory was on the
path and as `backend.db.*` when the repository root was also on the path.

The duplication is not cosmetic. Importing `db.base` and `backend.db.base` in
one interpreter produces two different `Base` objects and two different
`MetaData` registries for the same models, so a table created through one
identity is invisible to the other. The same shape applies to the signal
engine, the storage layer and the Celery application, each of which keeps
module level state. The quant test suite ran against the `src.*` copy while
the application ran against `lobster_quant.src.*`, so the suite could pass
against code the application never executed.

## Decision

Every Python file in this repository has exactly one importable name, and the
architecture check fails the build when a second one is introduced.

- The quant package is imported as `lobster_quant.src.*`. The quant directory
  is not on the path.
- The backend is imported with the backend directory on the path, so its
  modules are `db.*`, `workers.*`, `agent.*`, `api.*`, `services.*`, `rag.*`,
  `observability.*` and `deployment`. The repository root stays on the path
  for the quant package, so `backend.*` remains reachable on `sys.path`; no
  source file may use it, and the check fails when one does.
- The deployment settings, the Alembic configuration and the development
  start script declare the same path set: the repository root and the backend
  directory.
- Mock targets in tests use the canonical name, so a patched object is the
  object the production code actually holds.

The Celery task names stay `backend.workers.*`. They are identifiers on the
wire and in persisted rows, not Python import paths, and renaming them would
break jobs that are already queued.

## Enforcement

`python -m tools.architecture.check_architecture` reads the import graph from
the syntax tree and reports a `duplicate-identity` problem for any import that
resolves to a second name of a file in this repository. The same check runs in
`.github/workflows/ci.yml` and inside `pytest backend/tests`.

The check accepts one repair for each reported identity: import the canonical
name. The quant package is republished so that an install exposes
`lobster_quant` only.

The distribution was republished at `6c5e156`. The build declares which files
it ships, so the wheel holds the modules under `lobster_quant/src` and puts
no top level package called `src` on the path. An editable install offers the
same name. `tools/ci/check_packaged_names.py` builds the wheel, fails when a
second top level name appears or a module is missing, and runs in the
architecture job of the pipeline.

## Affected callers and migration

The change was one commit, `5df4dc7`: 82 import statements and 81 mock patch
strings moved to the canonical names, `alembic.ini` gained
`prepend_sys_path = . backend`, the Docker image stopped putting the quant
directory on the path, and the development start script and README were
updated to the same path set.

The republication was one commit, `6c5e156`: the build configuration of the
quant package, a check that inspects the wheel, the import names in the
Makefile and in three documents, and the readme of the package.

Reverting that commit restores the previous path set. No stored data changes
format, so the old and the new layout read the same rows, files and queues.

## Validation

The quant suite passes at 735 tests and the backend suite at 938 tests on the
canonical layout. `alembic upgrade head` applies all five migrations on a
fresh SQLite database. The architecture check reports no identity violation.

## Re-evaluation

Revisit this decision when the deployment stops putting the repository root
on the Python path, when the quant package is installed as a distribution, or
when a new top level directory is added to the backend. Each of those changes
the set of reachable aliases and needs the check to be re-pointed rather than
widened.
