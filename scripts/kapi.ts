import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { existsSync, readFileSync, realpathSync, statSync } from 'node:fs';
import { isAbsolute, relative, resolve } from 'node:path';
import { validateManifest } from './manifest.ts';

function gate(): void {
  const ci = process.env.CI !== undefined;
  const root = realpathSync(process.cwd());

  if (ci) {
    console.log('Modern gate: skipped in CI (modern.yml runs it separately).');
  } else {
    execFileSync('pwsh', ['-NoProfile', '-File', 'scripts/modern-gate.ps1'], { stdio: 'inherit' });
  }

  const manifest: unknown = JSON.parse(readFileSync('varlik-listesi.json', 'utf8'));
  const entries = validateManifest(manifest, readFileSync('docs/KAYNAKLAR.md', 'utf8'));
  if (ci) {
    console.log('Asset bytes and SHA256: skipped in CI (local production assets are not tracked).');
  } else {
    for (const entry of entries) {
      const filename = resolve(root, entry.path);
      if (!existsSync(filename)) throw new Error(`Missing asset: ${entry.path}`);
      const actual = realpathSync(filename);
      const rel = relative(root, actual);
      if (rel.startsWith('..') || isAbsolute(rel)) throw new Error(`Asset resolves outside repository: ${entry.path}`);
      const stat = statSync(actual);
      if (!stat.isFile() || stat.size !== entry.bytes) throw new Error(`Asset size mismatch: ${entry.path}`);
      const digest = createHash('sha256').update(readFileSync(actual)).digest('hex');
      if (digest !== entry.sha256) throw new Error(`Asset SHA256 mismatch: ${entry.path}`);
    }
    console.log(`Asset integrity: ${entries.length} entries verified.`);
  }
  console.log(`Asset sources: ${entries.length} entries verified.`);

  const paths = new Set(execFileSync('git', ['ls-files', '-z', '--cached', '--others', '--exclude-standard'], { encoding: 'utf8' }).split('\0').filter(Boolean));
  for (const path of paths) {
    if (existsSync(path) && statSync(path).size > 1_000_000) {
      throw new Error(`Repository file exceeds 1 MB: ${path}`);
    }
  }
  console.log(`Repository file size: ${paths.size} paths checked.`);
  console.log('Hepsi geçti.');
}

try {
  gate();
} catch (error) {
  console.error('Full gate failed:', error instanceof Error ? error.message : error);
  process.exitCode = 1;
}
