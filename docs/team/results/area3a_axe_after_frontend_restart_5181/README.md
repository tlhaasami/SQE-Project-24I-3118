# axe-core scan of the shared stack after the frontend restart (2026-11-25)

Why: the a11y fix (commit `36e7a6a`) had been verified on a separate dev server on port 5190 (`../area3a_axe_after_*.json`); the shared stack's frontend container on :5181 was still the pre-fix process. During packaging only the `frontend` service was recreated (`docker compose up -d --no-deps --force-recreate frontend`; db, redis and backend untouched; `/healthz/` 200 before and after).

Command (repo root, tests/team/e2e):

```bash
A11Y_LABEL=after_restart A11Y_OUT=docs/team/results/area3a_axe_after_frontend_restart_5181 \
  npx playwright test specs/a11y_axe.spec.ts
```

Result: 3 passed; all three screens (`/leads/new`, lead detail, lead edit) on **http://localhost:5181**: **0 violations**; `landmark-one-main` and `region` are in `passes` (the page has a `<main>` landmark). Same outcome as the 5190 after-fix run. Raw: the six `area3a_axe_after_restart_*.{json,html}` files in this folder.
