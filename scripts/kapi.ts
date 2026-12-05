import { execFileSync } from 'node:child_process';
import { readFileSync, realpathSync } from 'node:fs';
import { validateManifest, verifyAssetFiles, verifyRepositoryFileSizes } from './manifest.ts';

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
    verifyAssetFiles(root, entries);
    console.log(`Asset integrity: ${entries.length} entries verified.`);
  }
  console.log(`Asset sources: ${entries.length} entries verified.`);

  const paths = new Set(execFileSync('git', ['ls-files', '-z', '--cached', '--others', '--exclude-standard'], { encoding: 'utf8' }).split('\0').filter(Boolean));
  verifyRepositoryFileSizes(root, paths);
  console.log(`Repository file size: ${paths.size} paths checked.`);
  execFileSync(process.execPath, ['araclar/gezi-tarayici.ts'], { stdio: 'inherit' });
  console.log('Hepsi geçti.');
}

try {
  gate();
} catch (error) {
  console.error('Full gate failed:', error instanceof Error ? error.message : error);
  process.exitCode = 1;
}
