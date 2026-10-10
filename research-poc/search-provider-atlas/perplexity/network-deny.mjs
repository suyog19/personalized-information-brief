// Metadata-only local MCP: deny all socket connections, even with fixture auth.
import net from 'node:net';
net.Socket.prototype.connect = function () {
  throw new Error('Atlas metadata-only policy: outbound network denied');
};
globalThis.fetch = async function () {
  throw new Error('Atlas metadata-only policy: fetch denied');
};
