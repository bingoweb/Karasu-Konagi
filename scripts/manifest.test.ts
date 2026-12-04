import { describe, expect, test } from 'vitest';
import { validateManifest } from './manifest.ts';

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
