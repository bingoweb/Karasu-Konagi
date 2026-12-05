// The plan the tests walk: plan/konak.json, or the file GEZI_PLAN names (to check another version).
import { readFileSync } from 'node:fs';
import planVerisi from '../plan/konak.json' with { type: 'json' };
import { planOku, type Plan } from '../src/yuru/plan.ts';

const yol = process.env.GEZI_PLAN;
export const plan: Plan = planOku(yol ? JSON.parse(readFileSync(yol, 'utf8')) : planVerisi);
