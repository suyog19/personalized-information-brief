// External subprocess policy; the installed Brave package is left unchanged.
// Catalog sessions cannot fetch. A paid session permits exactly one fixed API GET.
import { createHash } from 'node:crypto';
const nativeFetch = globalThis.fetch;
const allowed = process.env.POC_ALLOWED_URL || '';
let issued = 0;
globalThis.fetch = async (input, init = {}) => {
  const url = typeof input === 'string' ? input : input.url;
  const canonical = (value) => {
    const parsed = new URL(value);
    const keys = [...parsed.searchParams.keys()];
    if (new Set(keys).size !== keys.length) throw new Error('POC duplicate field rejected');
    parsed.searchParams.sort();
    return parsed.toString();
  };
  if (!allowed || canonical(url) !== canonical(allowed) || issued !== 0 ||
      (init.method || 'GET') !== 'GET') {
    throw new Error('POC network policy blocked dispatch');
  }
  const parsed = new URL(url);
  if (parsed.origin !== 'https://api.search.brave.com' || parsed.pathname !== '/res/v1/web/search') {
    throw new Error('POC endpoint rejected');
  }
  issued++;
  process.stderr.write(JSON.stringify({poc_dispatch: issued, url_sha256:
    createHash('sha256').update(url).digest('hex'), redirect: 'error', retries: 0}) + '\n');
  const result = await nativeFetch(input, {...init, redirect: 'error',
    signal: AbortSignal.timeout(45000)});
  const headers = {};
  for (const [k, v] of result.headers) {
    if (/^(x-ratelimit-|x-request-id$|request-id$|cf-ray$|content-type$)/.test(k)) headers[k] = v;
  }
  process.stderr.write(JSON.stringify({poc_response_status: result.status, headers}) + '\n');
  return result;
};
