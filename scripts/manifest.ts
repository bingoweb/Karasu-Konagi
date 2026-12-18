import { createHash } from 'node:crypto';
import { existsSync, lstatSync, readdirSync, readFileSync, realpathSync, statSync } from 'node:fs';
import { isAbsolute, relative, resolve } from 'node:path';

export interface AssetEntry {
  readonly path: string;
  readonly bytes: number;
  readonly sha256: string;
  readonly source: string;
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

export function validateManifest(input: unknown, sourceDocument: string): AssetEntry[] {
  if (!Array.isArray(input)) throw new Error('Asset manifest must be an array');
  const usedSection = sourceDocument.split(/^## Kullanılanlar\s*$/mu)[1]?.split(/^## /mu)[0] ?? '';
  const documented = new Set(
    usedSection.split(/\r?\n/u)
      .filter((line) => line.startsWith('|'))
      .map((line) => line.split('|')[1]?.trim())
      .filter((name): name is string => Boolean(name) && name !== 'Ad' && !/^[-:]+$/u.test(name ?? '')),
  );
  const seen = new Set<string>();
  const entries: AssetEntry[] = [];
  for (const row of input as unknown[]) {
    if (!isRecord(row)) throw new Error('Asset manifest row must be an object');
    const { path, bytes, sha256, source } = row;
    if (typeof path !== 'string' || !path.startsWith('public/varlik/') ||
        path.split('/').some((segment) => segment === '' || segment === '.' || segment === '..' ||
          /[^\p{L}\p{N}_. -]/u.test(segment) || segment.endsWith('.') || segment.endsWith(' '))) {
      throw new Error('Invalid asset path');
    }
    const key = path.toLowerCase();
    if (seen.has(key)) throw new Error(`Duplicate asset path: ${path}`);
    if (typeof bytes !== 'number' || !Number.isSafeInteger(bytes) || bytes < 0) {
      throw new Error(`Invalid asset bytes: ${path}`);
    }
    if (typeof sha256 !== 'string' || !/^[a-f0-9]{64}$/u.test(sha256)) {
      throw new Error(`Invalid asset SHA256: ${path}`);
    }
    if (typeof source !== 'string' || !documented.has(source)) {
      throw new Error(`Undocumented asset source: ${path}`);
    }
    seen.add(key);
    entries.push({ path, bytes, sha256, source });
  }
  return entries;
}

export function verifyAssetFiles(root: string, entries: readonly AssetEntry[]): void {
  const repository = realpathSync(root);
  for (const entry of entries) {
    const filename = resolve(repository, entry.path);
    if (!existsSync(filename)) throw new Error(`Missing asset: ${entry.path}`);
    const actual = realpathSync(filename);
    const rel = relative(repository, actual);
    if (rel.startsWith('..') || isAbsolute(rel)) throw new Error(`Asset resolves outside repository: ${entry.path}`);
    const stat = statSync(actual);
    if (!stat.isFile() || stat.size !== entry.bytes) throw new Error(`Asset size mismatch: ${entry.path}`);
    const digest = createHash('sha256').update(readFileSync(actual)).digest('hex');
    if (digest !== entry.sha256) throw new Error(`Asset SHA256 mismatch: ${entry.path}`);
  }

  const listed = new Set(entries.map((entry) => entry.path));
  const assets = 'public/varlik';
  const directory = resolve(repository, assets);
  if (!existsSync(directory)) return;
  if (!lstatSync(directory).isDirectory()) throw new Error(`Invalid asset directory: ${assets}`);

  function verifyDirectory(path: string): void {
    for (const item of readdirSync(resolve(repository, path), { withFileTypes: true })) {
      const child = `${path}/${item.name}`;
      if (item.isDirectory()) {
        verifyDirectory(child);
      } else if (!item.isFile() || !listed.has(child)) {
        throw new Error(`Unlisted asset or unsupported file type: ${child}`);
      }
    }
  }
  verifyDirectory(assets);
}

export function verifyRepositoryFileSizes(root: string, paths: Iterable<string>): void {
  for (const path of paths) {
    const filename = resolve(root, path);
    // Figure builders load the scanned meshes in blender/sahne/varlik/ from git, so .npz files there may be larger.
    const [limit, label] = path.startsWith('kanit/') ? [400_000, '400 KB']
      : path.startsWith('blender/sahne/varlik/') && path.endsWith('.npz') ? [3_000_000, '3 MB']
      : [1_000_000, '1 MB'];
    if (existsSync(filename) && statSync(filename).size > limit) {
      throw new Error(`Repository file exceeds ${label}: ${path}`);
    }
  }
}
