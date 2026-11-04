import http from 'k6/http';
import { check } from 'k6';
import { Rate } from 'k6/metrics';

if (!__ENV.BASE_URL) throw new Error('BASE_URL must point to your authorized test environment');
const base = __ENV.BASE_URL.replace(/\/$/, '');
const rate = Number(__ENV.RATE || 5);
const apiFailures = new Rate('api_failures');
export const options = {
  scenarios: {
    customer_reads: {
      executor: 'ramping-arrival-rate', startRate: 1, timeUnit: '1s',
      preAllocatedVUs: 5, maxVUs: Number(__ENV.MAX_VUS || 30),
      stages: [
        { target: rate, duration: __ENV.RAMP_DURATION || '30s' },
        { target: rate, duration: __ENV.HOLD_DURATION || '2m' },
        { target: 0, duration: __ENV.COOLDOWN_DURATION || '20s' },
      ],
    },
  },
  // Example engineering gates; replace with agreed SLOs after measuring a baseline.
  thresholds: {
    http_req_failed: ['rate<0.01'],
    api_failures: ['rate<0.01'],
    http_req_duration: [`p(95)<${__ENV.P95_MS || 750}`],
    dropped_iterations: ['count==0'],
  },
};

export default function () {
  const databaseRead = __ENV.API_TOKEN && __ITER % 5 === 0;
  const path = databaseRead ? '/api/work-items?limit=20' : '/api/status';
  const params = { tags: { endpoint: databaseRead ? 'work-items' : 'status' }, timeout: '5s' };
  if (databaseRead) params.headers = { Authorization: `Bearer ${__ENV.API_TOKEN}` };
  const response = http.get(`${base}${path}`, params);
  const valid = check(response, {
    'HTTP 200': (r) => r.status === 200,
    'expected payload': (r) => {
      try { return databaseRead ? Array.isArray(r.json()) : r.json('status') === 'ok'; }
      catch (_) { return false; }
    },
  });
  apiFailures.add(!valid);
}
