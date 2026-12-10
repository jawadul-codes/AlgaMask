import { mkdirSync, writeFileSync } from 'node:fs';

const backend = process.env.ALGAMASK_RENDER_ORIGIN?.trim();
const output = { version: 3 };
if (backend) {
  if (!/^https:\/\/[a-z0-9][a-z0-9-]*\.onrender\.com$/.test(backend)) {
    throw new Error('ALGAMASK_RENDER_ORIGIN must be the HTTPS Render origin without a trailing slash');
  }
  output.routes = [{ src: '^/api/(.*)$', dest: `${backend}/$1` }];
}
mkdirSync('.vercel/output', { recursive: true });
writeFileSync('.vercel/output/config.json', JSON.stringify(output) + '\n');
