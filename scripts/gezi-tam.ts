// The complete K6 walk on demand: ten simulated minutes per rate and seed (the gate runs the short form).
import { spawnSync } from 'node:child_process';

// One command string: a shell with an argument list is deprecated (DEP0190).
const sonuc = spawnSync('pnpm exec vitest run test/gezi', {
  stdio: 'inherit',
  shell: true,
  env: { ...process.env, GEZI_TAM: '1' },
});
process.exitCode = sonuc.status ?? 1;
