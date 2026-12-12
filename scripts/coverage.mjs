import assert from "node:assert/strict";
import { createHash } from "node:crypto";

const sample = "A Ω س अ";
const fonts = ["amiri", "noto-sans", "noto-sans-arabic", "noto-sans-devanagari", "roboto"].map(id => `${id}@5.2.8`).sort();
export const sha = input => createHash("sha256").update(input).digest("hex");

export function canonical(value) {
  if (typeof value === "bigint") {
    assert(Number.isSafeInteger(Number(value)));
    return Number(value);
  }
  if (Array.isArray(value)) return value.map(canonical);
  if (value instanceof Map) return canonical(Object.fromEntries(value));
  if (value !== null && typeof value === "object") {
    return Object.fromEntries(Object.keys(value).sort().map(key => [key, canonical(value[key])]));
  }
  return value;
}

const pointsOf = text => [...new Set([...text].map(char => char.codePointAt(0)))].sort((a, b) => a - b);

function parse(token) {
  const value = token.trim().toUpperCase();
  const fixed = /^U\+([\dA-F]{1,6})(?:-([\dA-F]{1,6}))?$/.exec(value);
  if (fixed) return [parseInt(fixed[1], 16), parseInt(fixed[2] ?? fixed[1], 16)];
  assert(/^U\+[\dA-F]*\?+$/.test(value) && value.length <= 8);
  return [parseInt(value.slice(2).replaceAll("?", "0"), 16), parseInt(value.slice(2).replaceAll("?", "F"), 16)];
}

async function readFont(font) {
  const url = `https://cdn.jsdelivr.net/npm/@fontsource/${font}/unicode.json`;
  const response = await fetch(url, { signal: AbortSignal.timeout(20000) });
  assert(response.ok, `Fontsource HTTP ${response.status} for ${font}`);
  const intervals = Object.values(await response.json()).flatMap(value => value.split(",").map(parse));
  assert(intervals.length && intervals.every(([lo, hi]) => lo <= hi && hi <= 0x10ffff));
  return point => intervals.some(([lo, hi]) => lo <= point && point <= hi);
}

function plan(points, providers, copies) {
  const covers = subset => points.every(point => subset.some(i => providers[i](point)));
  const losses = subset => subset.every(lost => covers(subset.filter(i => i !== lost)));
  const candidates = [];
  for (let bits = 1; bits < (1 << fonts.length); bits++) {
    const subset = fonts.flatMap((_, i) => bits & (1 << i) ? [i] : []);
    if (covers(subset) && (copies === 1 || losses(subset))) candidates.push(subset);
  }
  if (!candidates.length) {
    const gaps = points.filter(point => providers.filter(has => has(point)).length < copies);
    return { minimum: null, optima: 0, example: [], required: [], gaps };
  }
  const minimum = Math.min(...candidates.map(subset => subset.length));
  const best = candidates.filter(subset => subset.length === minimum).map(subset => subset.map(i => fonts[i]));
  best.sort();
  return { minimum, optima: best.length, example: best[0], required: best[0].filter(font => best.every(set => set.includes(font))), gaps: [] };
}

export async function independentlyEvaluate() {
  const providers = await Promise.all(fonts.map(readFont));
  const points = pointsOf(sample);
  const id = sha(JSON.stringify([fonts, points]));
  const coverage = providers.map(has => points.reduce((bits, point, i) => has(point) ? bits | (1n << BigInt(i)) : bits, 0n).toString(16));
  const snapshot = canonical({ id, fonts, points, coverage, single: plan(points, providers, 1), resilient: plan(points, providers, 2) });
  const projections = [1, 2].map(copies => ({ text: "A Ω س", copies, plan: canonical(plan(pointsOf("A Ω س"), providers, copies)) }));
  return { snapshot, projections, steps: [{ label: "deploy" }, { label: "publish", method: "publish", args: [sample, fonts], record: snapshot }] };
}
