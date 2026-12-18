import { createHash } from 'node:crypto';
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { afterEach, beforeEach, describe, expect, test } from 'vitest';
import { validateManifest, verifyAssetFiles, verifyRepositoryFileSizes } from './manifest.ts';

const digest = 'a'.repeat(64);
const valid = { path: 'public/varlik/door.glb', bytes: 123, sha256: digest, source: 'Documented door' };
const sources = '## Kullanılanlar\n\n| Documented door | Model |';

describe('asset manifest', () => {
  test('accepts an empty inventory', () => {
    expect(validateManifest([], sources)).toEqual([]);
  });
  test('accepts a documented, well-formed entry', () => {
    expect(validateManifest([valid], sources)).toEqual([valid]);
  });
  test('rejects an undocumented source', () => {
    expect(() => validateManifest([{ ...valid, source: 'Unknown' }], sources)).toThrow(/source/i);
  });
  test('rejects an inventory source that has not been recorded as used', () => {
    const document = '## Elimizde olanlar\n| Documented door | Archive |\n## Kullanılanlar\n';
    expect(() => validateManifest([valid], document)).toThrow(/source/i);
  });
  test('rejects a malformed digest', () => {
    expect(() => validateManifest([{ ...valid, sha256: 'bad' }], sources)).toThrow(/sha256/i);
  });
  test('rejects traversal outside the asset directory', () => {
    expect(() => validateManifest([{ ...valid, path: 'public/varlik/../../package.json' }], sources)).toThrow(/path/i);
  });
  test('rejects repeated asset paths', () => {
    expect(() => validateManifest([valid, valid], sources)).toThrow(/duplicate/i);
  });
  test('rejects negative byte counts', () => {
    expect(() => validateManifest([{ ...valid, bytes: -1 }], sources)).toThrow(/bytes/i);
  });
});

describe('actual files', () => {
  let root: string;
  const content = Buffer.from('test asset');
  const asset = { ...valid, bytes: content.length, sha256: createHash('sha256').update(content).digest('hex') };

  function put(path: string, bytes: Buffer): void {
    const filename = join(root, path);
    mkdirSync(dirname(filename), { recursive: true });
    writeFileSync(filename, bytes);
  }

  beforeEach(() => { root = mkdtempSync(join(tmpdir(), 'karasu-manifest-')); });
  afterEach(() => { rmSync(root, { recursive: true, force: true }); });

  test('rejects a missing listed asset', () => {
    expect(() => verifyAssetFiles(root, [asset])).toThrow(/missing asset/i);
  });
  test('rejects an asset with the wrong size', () => {
    put(asset.path, Buffer.from('too short'));
    expect(() => verifyAssetFiles(root, [asset])).toThrow(/size mismatch/i);
  });
  test('rejects an asset with the wrong hash but correct size', () => {
    put(asset.path, Buffer.alloc(content.length));
    expect(() => verifyAssetFiles(root, [asset])).toThrow(/sha256 mismatch/i);
  });
  test('rejects an unlisted file in a nested asset folder', () => {
    put(asset.path, content);
    put('public/varlik/nested/extra.bin', Buffer.from('unlisted'));
    expect(() => verifyAssetFiles(root, [asset])).toThrow(/unlisted asset.*extra\.bin/i);
  });
  test('accepts an absent asset folder for an empty manifest', () => {
    expect(() => verifyAssetFiles(root, [])).not.toThrow();
  });
  test('accepts a matching asset with no unlisted files', () => {
    put(asset.path, content);
    expect(() => verifyAssetFiles(root, [asset])).not.toThrow();
  });
  test('rejects a repository file of 1,000,001 bytes', () => {
    put('docs/large.bin', Buffer.alloc(1_000_001));
    expect(() => verifyRepositoryFileSizes(root, ['docs/large.bin'])).toThrow(/1 MB.*large\.bin/i);
  });
  test('rejects an evidence file of 400,001 bytes', () => {
    put('kanit/D1/large.bin', Buffer.alloc(400_001));
    expect(() => verifyRepositoryFileSizes(root, ['kanit/D1/large.bin'])).toThrow(/400 KB.*large\.bin/i);
  });
  test('rejects a scanned figure mesh of 3,000,001 bytes', () => {
    put('blender/sahne/varlik/large.npz', Buffer.alloc(3_000_001));
    expect(() => verifyRepositoryFileSizes(root, ['blender/sahne/varlik/large.npz'])).toThrow(/3 MB.*large\.npz/i);
  });
  test('keeps the 1 MB limit for other files beside the figure meshes', () => {
    put('blender/sahne/varlik/large.jpg', Buffer.alloc(1_000_001));
    expect(() => verifyRepositoryFileSizes(root, ['blender/sahne/varlik/large.jpg'])).toThrow(/1 MB.*large\.jpg/i);
  });
  test('accepts the exact byte limits', () => {
    put('docs/limit.bin', Buffer.alloc(1_000_000));
    put('kanit/D1/limit.bin', Buffer.alloc(400_000));
    put('blender/sahne/varlik/limit.npz', Buffer.alloc(3_000_000));
    expect(() => verifyRepositoryFileSizes(root, ['docs/limit.bin', 'kanit/D1/limit.bin', 'blender/sahne/varlik/limit.npz'])).not.toThrow();
  });
});
