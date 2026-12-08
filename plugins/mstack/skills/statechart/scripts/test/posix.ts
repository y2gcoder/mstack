import { test as nodeTest, type TestContext } from "node:test";

export const onWindows = process.platform === "win32";

export const REPLAY_JAVA =
  "the record and replay harness hands TLC's JAVA to test/java.ts, a shebang script that Windows cannot spawn";

class PosixOnly extends Error {}

export function posixOnly(why: string) {
  if (onWindows) throw new PosixOnly(why);
}

type Body = (t: TestContext) => unknown;

export function test(name: string, body: Body): void;
export function test(name: string, options: object, body: Body): void;
export function test(name: string, second: object | Body, third?: Body) {
  const [options, body] = typeof second === "function" ? [{}, second] : [second, third as Body];
  nodeTest(name, options, async (t) => {
    try {
      await body(t);
    } catch (error) {
      if (!(error instanceof PosixOnly)) throw error;
      t.skip(error.message);
    }
  });
}
