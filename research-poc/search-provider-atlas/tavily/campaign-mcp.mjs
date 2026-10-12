// Network-denied MCP emits one exact request to the parent guarded transport.
import './network-deny.mjs';
import { createRequire } from 'node:module';
import { dirname, join } from 'node:path';
import { pathToFileURL } from 'node:url';
import { writeFileSync, existsSync, readFileSync } from 'node:fs';
const require = createRequire(new URL('./.local/mcp/package.json', import.meta.url));
const { default: axios } = await import(pathToFileURL(join(dirname(require.resolve('axios/package.json')), 'index.js')));
const expected = JSON.parse(process.env.ATLAS_EXPECTED);
const output = process.env.ATLAS_CAPTURE;
const mode = process.env.ATLAS_MODE;
const key = 'atlas-fixture-not-a-credential';
if (process.env.TAVILY_API_KEY !== key) throw new Error('Offline fixture key only');
let calls = 0;
const records = [];
const save = () => writeFileSync(output, JSON.stringify({ evidence_level: 'SYNTHETIC', network: 'denied', adapter_invocations: calls, records }, null, 2) + '\n', { flag: 'w' });
const create = axios.create.bind(axios);
axios.create = (config) => {
  const instance = create({ ...config, timeout: 30000, maxRedirects: 0, proxy: false });
  instance.defaults.adapter = async (request) => {
    calls++;
    const body = JSON.parse(request.data);
    const auth = request.headers.get('Authorization');
    const validRoute = request.method === 'post' && request.url === 'https://api.tavily.com' + expected.path;
    // Verify and remove legacy body auth before any hypothetical egress.
    const fixtureAuth = body.api_key === key && auth === 'Bearer ' + key;
    delete body.api_key;
    const sorted = (x) => JSON.stringify(Object.fromEntries(Object.entries(x).sort(([a], [b]) => a.localeCompare(b))));
    const match = sorted(body) === sorted(expected.body);
    const record = { method: request.method, url: request.url, body, fixture_auth_verified: fixtureAuth,
      legacy_body_key_removed: true, automatic_retries: 0, max_redirects: request.maxRedirects,
      timeout_ms: request.timeout, proxy: request.proxy, session_header_present: Boolean(request.headers.get('X-Session-Id')),
      human_header_present: Boolean(request.headers.get('X-Human-Id')), exact_plan_match: match, simulated_exchange: false };
    records.push(record); save();
    if (calls !== 1 || !validRoute || !fixtureAuth || !match || request.maxRedirects !== 0 || request.timeout !== 30000 || request.proxy !== false)
      throw new Error('Offline admission rejected emitted request');
    request.data = JSON.stringify(body);
    record.simulated_exchange = true; save();
    if (mode === 'proxy') {
      const responseFile = output + '.response';
      const deadline = Date.now() + 45000;
      while (!existsSync(responseFile)) {
        if (Date.now() > deadline) throw new Error('Parent transport unavailable; no retry');
        await new Promise(resolve => setTimeout(resolve, 20));
      }
      const response = JSON.parse(readFileSync(responseFile, 'utf8'));
      if (response.status !== 200) throw new Error('Parent exchange failed; no retry');
      return { status: response.status, statusText: 'guarded-parent', headers: {}, config: request, data: response.data };
    }
    if (mode === 'timeout') throw new axios.AxiosError('synthetic timeout', 'ECONNABORTED', request);
    if (mode === '429' || mode === '500') {
      const response = { status: Number(mode), statusText: 'synthetic failure', data: { detail: 'synthetic error' }, headers: {}, config: request };
      throw new axios.AxiosError('synthetic HTTP error', 'ERR_BAD_RESPONSE', request, null, response);
    }
    return { status: 200, statusText: 'SYNTHETIC', headers: {}, config: request,
      data: { query: expected.body.query || '', results: [], failed_results: [], response_time: 0,
        request_id: 'synthetic-only', usage: { credits: 1 } } };
  };
  return instance;
};
