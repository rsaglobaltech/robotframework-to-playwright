import { expect as baseExpect, test, type Expect } from '@playwright/test';

/**
 * Links migrated tests to their Robot Framework originals.
 *
 *   test('Valid login', rf('Suite/login.robot::Valid Login', ['smoke']), async ({ page }) => {
 *     await check('Resources/login.resource/greeting-should-name#2', async (expect) => {
 *       await expect(page.locator('#greeting')).toHaveText('Welcome, demo');
 *     });
 *   });
 *
 * A check body holds only expect calls, on the `expect` it receives. It may run more than once:
 * with RFMIG_MUTATE=1 each expect is also inverted, to prove that the assertion can fail.
 */

type Matcher = { matcher: string; expected: string | null; negated: boolean; regex?: boolean };
type Any = any; // The proxies below forward to Playwright's own typed API.

// Short, because the original just passed: the inverted check must fail now, not after the page changes.
const INVERTED_TIMEOUT = 200;
const mutating = () => process.env.RFMIG_MUTATE === '1';
const suiteEvidence: string[] = [];
const flushed = new Set<string>();

export function rf(id: string, tags: string[] = []) {
  return {
    tag: tags.map((t) => `@${t.trim().replace(/^@/, '').replace(/\s+/g, '-')}`),
    annotation: { type: 'rf-id', description: id },
  };
}

const secrets = () =>
  Object.entries(process.env).filter(([k, v]) => v && v.length > 3 && /pass|pwd|secret|token|api_?key/i.test(k)).map(([, v]) => v);

function describe(value: unknown): Pick<Matcher, 'expected' | 'regex'> {
  if (value === undefined || value === null) return { expected: null };
  if (value instanceof RegExp) return { expected: String(value), regex: true };
  if (typeof value === 'object') return { expected: Array.isArray(value) ? JSON.stringify(value) : null };
  return { expected: secrets().includes(String(value)) ? '***' : String(value) };
}

function trackedExpect(log: Matcher[], invertIndex: number): Expect {
  const wrapMatchers = (subject: Any, negated: boolean): Any =>
    new Proxy(subject, {
      get(_target, prop: string) {
        if (prop === 'not') return wrapMatchers(subject, !negated);
        if (prop === 'resolves' || prop === 'rejects') return wrapMatchers(subject[prop], negated);
        if (typeof subject[prop] !== 'function') return subject[prop];
        return (...args: unknown[]) => {
          const keyed = ['toHaveAttribute', 'toHaveCSS', 'toHaveJSProperty', 'toHaveProperty'].includes(prop);
          const index = log.push({ matcher: prop, negated, ...describe(args[keyed ? 1 : 0]) }) - 1;
          const flip = index === invertIndex;
          const side = negated !== flip ? subject.not : subject;
          const last = args.at(-1);
          const timed = invertIndex >= 0 && typeof last === 'object' && last !== null && 'timeout' in last;
          return side[prop](...(timed ? [...args.slice(0, -1), { ...last, timeout: INVERTED_TIMEOUT }] : args));
        };
      },
    });
  const wrap = (impl: Any): Any =>
    new Proxy(impl, {
      apply: (_t, _self, args) => wrapMatchers(impl(...args), false),
      get(_t, prop: string) {
        if (prop === 'soft') throw new Error('expect.soft would hide a failure; use expect');
        if (prop === 'poll') return (...args: unknown[]) => wrapMatchers(impl.poll(...args), false);
        if (prop === 'configure') return (options: object) => wrap(impl.configure(options));
        return impl[prop];
      },
    });
  return wrap(invertIndex >= 0 ? baseExpect.configure({ timeout: INVERTED_TIMEOUT }) : baseExpect);
}

function record(type: string, description: string) {
  const info = test.info();
  if (info.title.startsWith('beforeAll')) {
    if (type === 'rf-evidence') suiteEvidence.push(description);
    return;
  }
  if (!flushed.has(info.testId)) {
    flushed.add(info.testId);
    for (const d of suiteEvidence) info.annotations.push({ type: 'rf-evidence', description: d });
  }
  info.annotations.push({ type, description });
}

async function canFail(body: (expect: Expect) => Promise<void> | void, count: number): Promise<boolean> {
  for (let i = 0; i < count; i++) {
    try {
      await body(trackedExpect([], i));
      return false;
    } catch (error) {
      const e = error as { matcherResult?: unknown; message?: string };
      if (!e.matcherResult && !/expect/i.test(e.message ?? '')) return false;
    }
  }
  return count > 0;
}

/** Run one source assertion (or wait) and record that it ran. The id comes from graph.json. */
export async function check(id: string, body: (expect: Expect) => Promise<void> | void): Promise<void> {
  await test.step(`[${id}]`, async () => {
    const expects: Matcher[] = [];
    let passed = false;
    let effective: boolean | null = null;
    try {
      await body(trackedExpect(expects, -1));
      passed = true;
      if (mutating()) effective = await canFail(body, expects.length);
    } finally {
      record('rf-evidence', JSON.stringify({ id, expects, passed, effective }));
    }
  });
}

/** Run the counterpart of a Robot test teardown, from afterEach. */
export async function cleanup(body: () => Promise<void>): Promise<void> {
  await test.step('[teardown]', body);
  record('rf-teardown', 'test-teardown');
}

/** Run the counterpart of a Robot suite teardown, from afterAll. The validation compares what it does. */
export async function suiteCleanup(body: () => Promise<void>): Promise<void> {
  await test.step('[suite-teardown]', body);
}
