// Freezes Node's idea of "now" at FAKE_NOW, a local wall time such as 2026-03-06T23:30.
// tzmatrix.py adds `--require <this file>` to NODE_OPTIONS, so it loads in every Node
// process, including test workers. The clock starts at FAKE_NOW (read in the process's
// own TZ) and then runs normally. Without FAKE_NOW it does nothing.
// Covers Date.now() and new Date() with no arguments. Test frameworks with their own fake
// timers (jest.useFakeTimers, vi.setSystemTime) override it while they are active.
'use strict';
const fake = process.env.FAKE_NOW;
if (fake) {
  const RealDate = Date;
  const m = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})/.exec(fake);
  if (!m) {
    process.stderr.write(`FAKE_NOW=${fake}: expected local time like 2026-03-06T23:30\n`);
  } else {
    const target = new RealDate(+m[1], +m[2] - 1, +m[3], +m[4], +m[5]).getTime();
    const offset = target - RealDate.now();
    const fakeNow = () => RealDate.now() + offset;
    function FakeDate(...args) {
      if (!new.target) return new RealDate(fakeNow()).toString();
      return args.length === 0 ? new RealDate(fakeNow()) : new RealDate(...args);
    }
    FakeDate.prototype = RealDate.prototype;
    FakeDate.now = fakeNow;
    FakeDate.parse = RealDate.parse;
    FakeDate.UTC = RealDate.UTC;
    Object.defineProperty(FakeDate, Symbol.hasInstance, { value: (x) => x instanceof RealDate });
    globalThis.Date = FakeDate;
  }
}
