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
