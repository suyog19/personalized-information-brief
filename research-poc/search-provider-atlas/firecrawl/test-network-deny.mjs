import './network-deny.mjs';
import assert from 'node:assert/strict';
import net from 'node:net';
import tls from 'node:tls';
import http from 'node:http';
import https from 'node:https';
import dgram from 'node:dgram';
import dns from 'node:dns';
for (const call of [
  () => net.connect(9, '192.0.2.1'),
  () => new net.Socket().connect(9, '127.0.0.1'),
  () => tls.connect(443, 'example.com'),
  () => http.request('http://example.com'),
  () => https.get('https://example.com'),
  () => dgram.createSocket('udp4'),
  () => dns.lookup('example.com'),
  () => fetch('https://example.com'),
  () => new WebSocket('wss://example.com'),
]) assert.throws(call, /network denied/);
console.log('9 network entry points denied before provider package loading');
