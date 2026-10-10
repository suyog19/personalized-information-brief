// Actual MCP SDK negotiation with the unmodified official local server.
// In-memory transport avoids Windows STDIO startup behavior; no service calls.
import { createPerplexityServer } from './.local/mcp/node_modules/@perplexity-ai/mcp-server/dist/server.js';
import { Client } from './.local/mcp/node_modules/@modelcontextprotocol/sdk/dist/esm/client/index.js';
import { InMemoryTransport } from './.local/mcp/node_modules/@modelcontextprotocol/sdk/dist/esm/inMemory.js';

const [clientTransport, serverTransport] = InMemoryTransport.createLinkedPair();
const requests = [];
const responses = [];
const sendRequest = clientTransport.send.bind(clientTransport);
clientTransport.send = async (message, options) => {
  if (!['initialize', 'notifications/initialized', 'tools/list'].includes(message.method)) {
    throw new Error('Method outside metadata authorization');
  }
  requests.push(message);
  return sendRequest(message, options);
};
const sendResponse = serverTransport.send.bind(serverTransport);
serverTransport.send = async (message, options) => {
  responses.push(message);
  return sendResponse(message, options);
};
const server = createPerplexityServer('atlas-local-metadata');
const client = new Client({ name: 'PII-Atlas-Metadata-Only', version: '0.1' });
await server.connect(serverTransport);
await client.connect(clientTransport);
await client.listTools();
console.log(JSON.stringify(requests.map(request => ({
  request,
  response: request.id === undefined ? null : responses.find(r => r.id === request.id)
}))));
await client.close();
