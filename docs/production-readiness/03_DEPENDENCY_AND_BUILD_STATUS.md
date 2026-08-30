# Dependency and Build Status

## Backend

`backend/requirements.txt` explicitly pins Motor and the imported Resend SDK. Runtime and tooling packages are currently mixed in one fully pinned file. The Docker build no longer edits the manifest or ignores private-index installation failures. The private `emergentintegrations` package remains a supply/build dependency and must be made available through an authenticated immutable index.

Deterministic commands:

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install --require-hashes -r backend/requirements.txt  # target; hashes still missing
python -m pytest backend/tests
```

Exact versions improve repeatability, but absence of hashes and private package availability mean the backend supply chain is `PARTIAL`.

## Frontend

npm is canonical (`packageManager: npm@10.8.2`) with Node 20–22. React was aligned to 18.3.1 and `date-fns` to 3.6.0 to satisfy `react-day-picker@8.10.1` peer requirements. A lockfile could not be generated because the environment proxy returned HTTP 403 for the npm registry. This is an unresolved code-controlled launch gate: generate and commit `frontend/package-lock.json`, then update the frontend Dockerfile to use `npm ci`.

Required commands:

```bash
cd frontend
npm install --package-lock-only
npm ci
npm run build
CI=true npm test -- --watchAll=false
npm audit --omit=dev
```

Do not use Yarn or `--legacy-peer-deps`; do not publish until `npm ci` and build pass from the committed lockfile.

## P0 closure execution update

The peer-conflicting Babel proposal package was removed. Lock generation was retried online, offline, and without proxy variables. The proxy returned 403, offline metadata for CRACO was absent, and direct network access hung until terminated. Therefore `package-lock.json`, `npm ci`, build, test, and audit remain externally blocked in this environment, but a reproducible frontend build has still not been demonstrated and remains a launch gate.

A clean Python virtual environment was created and `pip install -r backend/requirements.txt` was attempted. The package proxy returned 403 before the first package. Pure integrity/configuration tests pass in the base execution image; dependency-backed tests are not reported as passing.

## Final execution gate evidence

Host versions: Node `v24.15.0`, npm `11.4.2`, Python `3.14.4`. The committed isolated gate deliberately uses Node 20 and Python 3.11. `npm install --package-lock-only` failed with HTTP 403 fetching `@craco/craco`; consequently `package-lock.json` is absent and `npm ci` failed by design. A fresh virtualenv install failed with HTTP 403 before `aiohappyeyeballs`; full pytest then failed collection for unavailable declared dependencies. `ops/launch-gate/run.sh` was attempted and failed immediately because Docker is not installed on this host. None of these is a passing build.

The final execution request was repeated after commit: lock generation again returned HTTP 403 for `@craco/craco`; the full suite again failed collection on unavailable manifest dependencies. No new passing build evidence was produced.
