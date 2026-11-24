// Area 3b - k6 OSS workload for W1 "create a lead": POST /api/leads/.
// Targets (fixed before the runs): docs/team/results/area3b_perf_targets.md
//
// Run (via scripts/team/run_perf.sh), e.g.:
//   docker run --rm --network area3b_default -v <out>:/out -v <this dir>:/scripts \
//     -e BASE_URL=http://backend:8000 -e TOKEN=<USER access JWT> -e VUS=5 -e RUN_ID=wl5_runA \
//     grafana/k6 run /scripts/create_lead.js --out json=/out/wl5_runA_points.json.gz
//
// Shape: ramping-vus 0 -> VUS over RAMP_S (default 10 s), then VUS held for
// STEADY_S (default 70 s). Every request is tagged phase=ramp|steady by its
// START time relative to the scenario start; all reported metrics use
// phase=steady only. No think time (back-to-back requests per VU).
// Every request uses a unique synthetic e-mail (perf.<run>.<vu>.<iter>.<hex>@example.com),
// so duplicate-e-mail 400s (BR-04) are not expected; if any occur they are
// counted as expected_rejections, never as unexpected failures.
import http from 'k6/http';
import { check } from 'k6';
import exec from 'k6/execution';
import crypto from 'k6/crypto';
import { Counter, Rate } from 'k6/metrics';

const BASE_URL = __ENV.BASE_URL || 'http://backend:8000';
const TOKEN = __ENV.TOKEN;
const VUS = parseInt(__ENV.VUS || '1', 10);
const RAMP_S = parseInt(__ENV.RAMP_S || '10', 10);
const STEADY_S = parseInt(__ENV.STEADY_S || '70', 10);
const RUN_ID = __ENV.RUN_ID || `run${Date.now()}`;
const OUT_DIR = __ENV.OUT_DIR || '/out';
// Limits from area3b_perf_targets.md: WL-1 500 ms, WL-5 1000 ms; < 1 % unexpected.
const P95_LIMIT_MS = parseFloat(__ENV.P95_LIMIT_MS || (VUS > 1 ? '1000' : '500'));
const FAIL_LIMIT = parseFloat(__ENV.FAIL_LIMIT || '0.01');

const unexpected = new Rate('unexpected_failures');
const expectedRejections = new Counter('expected_rejections');
const ok200 = new Counter('created_ok');
const unexpectedByStatus = new Counter('unexpected_by_status');

export const options = {
  scenarios: {
    create_lead: {
      executor: 'ramping-vus',
      startVUs: 0,
      stages: [
        { duration: `${RAMP_S}s`, target: VUS },
        { duration: `${STEADY_S}s`, target: VUS }
      ],
      gracefulRampDown: '0s',
      gracefulStop: '60s'
    }
  },
  thresholds: {
    // Sub-metrics on the steady window; they also make k6 export these values.
    'http_req_duration{phase:steady}': [`p(95)<=${P95_LIMIT_MS}`],
    'unexpected_failures{phase:steady}': [`rate<${FAIL_LIMIT}`],
    'http_reqs{phase:steady}': ['count>0'],
    'http_reqs{phase:ramp}': ['count>=0'],
    'expected_rejections{phase:steady}': ['count>=0'],
    'created_ok{phase:steady}': ['count>=0']
  },
  summaryTrendStats: ['avg', 'min', 'med', 'max', 'p(90)', 'p(95)', 'p(99)', 'count'],
  noConnectionReuse: false,
  userAgent: 'sqe-area3b-k6'
};

export function setup() {
  if (!TOKEN) throw new Error('TOKEN (USER access JWT for the isolated stack) is required');
  const r = http.get(`${BASE_URL}/api/leads/?limit=1`, { headers: { Authorization: `Bearer ${TOKEN}` }, tags: { phase: 'setup' } });
  if (r.status !== 200) throw new Error(`token check failed: ${r.status} ${r.body}`);
  return {};
}

export default function () {
  const elapsed = Date.now() - exec.scenario.startTime;
  const phase = elapsed < RAMP_S * 1000 ? 'ramp' : elapsed < (RAMP_S + STEADY_S) * 1000 ? 'steady' : 'tail';
  const uniq = `${RUN_ID}.${exec.vu.idInTest}.${exec.vu.iterationInScenario}.${crypto.hexEncode(crypto.randomBytes(4))}`;
  const body = JSON.stringify({
    first_name: 'Perf',
    last_name: `Load ${uniq}`,
    email: `perf.${uniq}@example.com`,
    company_name: `Perf Co ${uniq}`,
    status: 'assigned',
    opportunity_amount: '1000.00',
    probability: 20
  });
  const res = http.post(`${BASE_URL}/api/leads/`, body, {
    headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${TOKEN}` },
    tags: { phase, name: 'POST /api/leads/' },
    timeout: '60s'
  });
  let json = null;
  try { json = res.json(); } catch (_) { json = null; }
  const created = res.status === 200 && json && json.error === false && !!json.id;
  const dupEmail = res.status === 400 && typeof res.body === 'string' && res.body.includes('already uses that email');
  check(res, { 'created (200 + id)': () => created }, { phase });
  if (created) ok200.add(1, { phase });
  if (dupEmail) expectedRejections.add(1, { phase });
  const bad = !created && !dupEmail;
  unexpected.add(bad ? 1 : 0, { phase });
  if (bad) {
    unexpectedByStatus.add(1, { phase, status: String(res.status) });
    console.warn(`unexpected ${phase} status=${res.status} err=${res.error || ''} body=${String(res.body).slice(0, 200)}`);
  }
}

export function handleSummary(data) {
  const m = data.metrics;
  const v = (name, stat) => (m[name] && m[name].values ? m[name].values[stat] : null);
  const steadyCount = v('http_reqs{phase:steady}', 'count') || 0;
  const result = {
    run_id: RUN_ID,
    vus: VUS,
    ramp_s: RAMP_S,
    steady_window_s: STEADY_S,
    base_url: BASE_URL,
    steady: {
      requests: steadyCount,
      requests_per_s: +(steadyCount / STEADY_S).toFixed(2),
      p95_ms: v('http_req_duration{phase:steady}', 'p(95)'),
      p90_ms: v('http_req_duration{phase:steady}', 'p(90)'),
      p99_ms: v('http_req_duration{phase:steady}', 'p(99)'),
      median_ms: v('http_req_duration{phase:steady}', 'med'),
      avg_ms: v('http_req_duration{phase:steady}', 'avg'),
      max_ms: v('http_req_duration{phase:steady}', 'max'),
      created_ok: v('created_ok{phase:steady}', 'count') || 0,
      expected_rejections: v('expected_rejections{phase:steady}', 'count') || 0,
      unexpected_failure_rate: v('unexpected_failures{phase:steady}', 'rate'),
      unexpected_failure_pct: v('unexpected_failures{phase:steady}', 'rate') === null ? null : +(100 * v('unexpected_failures{phase:steady}', 'rate')).toFixed(3)
    },
    ramp_requests_excluded: v('http_reqs{phase:ramp}', 'count') || 0,
    all_phases_requests: v('http_reqs', 'count'),
    limits: { p95_ms: P95_LIMIT_MS, unexpected_failure_rate_lt: FAIL_LIMIT },
    thresholds_ok: Object.fromEntries(Object.entries(m).filter(([, x]) => x.thresholds).map(([k, x]) => [k, Object.values(x.thresholds).every((t) => t.ok)]))
  };
  result.meets_limits = result.steady.p95_ms !== null && result.steady.p95_ms <= P95_LIMIT_MS && result.steady.unexpected_failure_rate < FAIL_LIMIT;
  const text = [
    `=== area3b k6 ${RUN_ID} (VUs=${VUS}, steady window ${STEADY_S}s after ${RAMP_S}s ramp) ===`,
    `steady requests: ${steadyCount}  (ramp excluded: ${result.ramp_requests_excluded})`,
    `p95: ${result.steady.p95_ms && result.steady.p95_ms.toFixed(1)} ms (limit ${P95_LIMIT_MS})  median: ${result.steady.median_ms && result.steady.median_ms.toFixed(1)} ms  p99: ${result.steady.p99_ms && result.steady.p99_ms.toFixed(1)} ms  max: ${result.steady.max_ms && result.steady.max_ms.toFixed(1)} ms`,
    `throughput: ${result.steady.requests_per_s} req/s`,
    `unexpected failures: ${result.steady.unexpected_failure_pct} % (limit < ${FAIL_LIMIT * 100} %)  expected 400 duplicate rejections: ${result.steady.expected_rejections}`,
    `meets limits: ${result.meets_limits}`,
    ''
  ].join('\n');
  return {
    stdout: text,
    [`${OUT_DIR}/${RUN_ID}_summary.json`]: JSON.stringify({ area3b: result, k6_summary: data }, null, 2),
    [`${OUT_DIR}/${RUN_ID}_summary.txt`]: text
  };
}
