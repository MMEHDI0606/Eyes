import { execSync } from 'node:child_process';

// Port 8100 is the fixture API in playwright.config.ts. --clear because Metro caches inlined values.
execSync('npx expo export --platform web --clear', {
  stdio: 'inherit',
  env: { ...process.env, EXPO_PUBLIC_API_URL: 'http://127.0.0.1:8100' },
});
