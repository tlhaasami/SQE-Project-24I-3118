// Area 3b: mint fresh JWTs for the seeded team users (ADMIN / USER / USER2)
// before every security run. Uses the read-only helper
// scripts/team/mint_tokens.py inside the backend container (same helper as the
// real sign-in paths, `OrgAwareRefreshToken.for_user_and_org`). Touches no data.
// Output: tests/team/.auth/area3b_tokens.json (gitignored). Our own file, so we
// never race other workstreams that rewrite team_seed.json.
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { REPO_ROOT, TOKENS_FILE, RAW_DIR } from './lib';

export default async function globalSetup() {
  const script = fs.readFileSync(path.join(REPO_ROOT, 'scripts/team/mint_tokens.py'));
  // CI suites run their own compose project and export TEAM_COMPOSE
  // (scripts/team/lib_ci_stack.sh); locally it is the developer stack.
  const dc = (process.env.TEAM_COMPOSE ?? 'docker compose').split(/\s+/).filter(Boolean);
  const r = spawnSync(dc[0], [...dc.slice(1), 'exec', '-T', 'backend', 'python', 'manage.py', 'shell'], {
    cwd: REPO_ROOT,
    input: script,
    encoding: 'utf8',
    timeout: 120_000
  });
  const out = `${r.stdout ?? ''}`;
  const m = out.match(/TEAM_SEED_JSON_BEGIN\s*([\s\S]*?)\s*TEAM_SEED_JSON_END/);
  if (r.status !== 0 || !m) {
    throw new Error(`Token minting failed (exit ${r.status}).\nstdout:\n${out}\nstderr:\n${r.stderr}`);
  }
  const doc = JSON.parse(m[1]);
  for (const k of ['admin', 'user', 'user2']) {
    if (!doc.users?.[k]?.access) throw new Error(`No token minted for ${k}: is the team seed present?`);
  }
  doc.minted_at = new Date().toISOString();
  fs.mkdirSync(path.dirname(TOKENS_FILE), { recursive: true });
  fs.writeFileSync(TOKENS_FILE, JSON.stringify(doc, null, 2));
  fs.mkdirSync(RAW_DIR, { recursive: true });
  console.log(`[area3b global-setup] tokens minted for org ${doc.org.name} (${doc.org.id})`);
}
