// Ports: 8100 is the fixture API (e2e/fixture_api.py, seeded temporary database).
//        8101 is the exported site in dist/ (e2e/static_server.py).
// dist/ must be exported with EXPO_PUBLIC_API_URL=http://127.0.0.1:8100; `npm run test:e2e` does that.
import path from 'node:path';

import { defineConfig } from '@playwright/test';

const python = path.join('..', 'backend', '.venv', process.platform === 'win32' ? 'Scripts' : 'bin', 'python');

export default defineConfig({
  testDir: 'e2e',
  reporter: [['list'], ['html', { open: 'never' }]],
  use: {
    baseURL: 'http://127.0.0.1:8101',
    channel: 'chrome', // the installed Google Chrome; 'msedge' also works
    trace: 'retain-on-failure',
  },
  projects: [
    { name: 'desktop', use: { viewport: { width: 1280, height: 800 } } },
    { name: 'phone', use: { viewport: { width: 375, height: 812 } } },
  ],
  webServer: [
    { command: `"${python}" e2e/fixture_api.py 8100`, url: 'http://127.0.0.1:8100/api/method' },
    { command: `"${python}" e2e/static_server.py 8101`, url: 'http://127.0.0.1:8101/' },
  ],
});
