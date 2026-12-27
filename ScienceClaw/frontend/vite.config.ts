import { defineConfig, type Plugin } from 'vite';
import vue from '@vitejs/plugin-vue';
import monacoEditorPlugin from 'vite-plugin-monaco-editor';
import { resolve } from 'path';
import http from 'node:http';
import net from 'node:net';
import type { IncomingMessage, ServerResponse } from 'node:http';
import type { Duplex } from 'node:stream';

async function isSandboxAuthorized(req: IncomingMessage): Promise<boolean> {
  const backend = (process.env.BACKEND_URL || 'http://localhost:12001').replace(/\/$/, '');
  const headers: Record<string, string> = {};
  if (req.headers.cookie) headers.cookie = String(req.headers.cookie);
  if (req.headers.authorization) headers.authorization = String(req.headers.authorization);
  try {
    const response = await fetch(`${backend}/api/v1/auth/verify`, { headers });
    return response.status === 204 || response.status === 200;
  } catch {
    return false;
  }
}

function proxySandboxHttp(req: IncomingMessage, res: ServerResponse, target: URL) {
  const path = (req.url || '/').replace(/^\/sandbox/, '') || '/';
  const proxyReq = http.request(
    {
      protocol: target.protocol,
      hostname: target.hostname,
      port: target.port,
      method: req.method,
      path,
      headers: {
        ...req.headers,
        host: target.host,
      },
    },
    (proxyRes) => {
      res.writeHead(proxyRes.statusCode || 502, proxyRes.headers);
      proxyRes.pipe(res);
    }
  );
  proxyReq.on('error', () => {
    if (!res.headersSent) {
      res.statusCode = 502;
    }
    res.end('Sandbox unavailable');
  });
  req.pipe(proxyReq);
}

function proxySandboxUpgrade(req: IncomingMessage, socket: Duplex, head: Buffer, target: URL) {
  const path = (req.url || '/').replace(/^\/sandbox/, '') || '/';
  const port = Number(target.port || (target.protocol === 'https:' ? 443 : 80));
  const upstream = net.connect(port, target.hostname, () => {
    const lines = [`${req.method || 'GET'} ${path} HTTP/1.1`, `Host: ${target.host}`];
    for (const [key, value] of Object.entries(req.headers)) {
      if (!value || key.toLowerCase() === 'host') continue;
      lines.push(`${key}: ${Array.isArray(value) ? value.join(', ') : value}`);
    }
    upstream.write(`${lines.join('\r\n')}\r\n\r\n`);
    if (head.length) upstream.write(head);
    socket.pipe(upstream);
    upstream.pipe(socket);
  });
  upstream.on('error', () => socket.destroy());
  socket.on('error', () => upstream.destroy());
}

function sandboxAuthProxy(): Plugin {
  const target = new URL(process.env.SANDBOX_URL || 'http://localhost:18080');
  return {
    name: 'scienceclaw-sandbox-auth-proxy',
    configureServer(server) {
      server.middlewares.use(async (req, res, next) => {
        if (!req.url?.startsWith('/sandbox')) {
          next();
          return;
        }
        if (!(await isSandboxAuthorized(req))) {
          res.statusCode = 401;
          res.end('Unauthorized');
          return;
        }
        proxySandboxHttp(req, res, target);
      });
      return () => {
        server.httpServer?.on('upgrade', async (req, socket, head) => {
          if (!req.url?.startsWith('/sandbox')) return;
          if (!(await isSandboxAuthorized(req))) {
            socket.write('HTTP/1.1 401 Unauthorized\r\nConnection: close\r\n\r\n');
            socket.destroy();
            return;
          }
          proxySandboxUpgrade(req, socket, head, target);
        });
      };
    },
  };
}

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [
    vue(),
    (monacoEditorPlugin as any).default({}),
    sandboxAuthProxy(),
  ],
  resolve: {
    alias: {
      '@': resolve(__dirname, 'src')
    }
  },
  optimizeDeps: {
    include: ['lucide-vue-next'],
  },
  server: {
    host: true,
    port: 5173,
    proxy: {
      '/api': {
        target: process.env.BACKEND_URL || 'http://localhost:12001',
        changeOrigin: true,
        ws: true,
      },
      '/task-service': {
        target: process.env.TASK_SERVICE_URL || 'http://localhost:12002',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/task-service/, ''),
      },
    },
  },
}); 