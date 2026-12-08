"""Freezes Python's idea of "now" at FAKE_NOW, a local wall time such as 2026-03-06T23:30.

tzmatrix.py puts this folder on PYTHONPATH, so Python loads it at startup in every test
process. The clock starts at FAKE_NOW (read in the process's own TZ) and then runs
normally, so timeouts and durations still work. Without FAKE_NOW it does nothing.

Covers time.time/time_ns/localtime/gmtime/ctime/strftime/asctime and datetime.now/utcnow/today,
date.today. Code that reads the clock in C extensions or other processes is not affected.
"""
import os
import sys


def _chain_original():
    # Ubuntu, Debian and some venvs ship their own sitecustomize: load it too.
    here = os.path.dirname(os.path.abspath(__file__))
    saved = list(sys.path)
    this = sys.modules.pop("sitecustomize", None)
    try:
        sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != here]
        import importlib
        importlib.import_module("sitecustomize")
    except ImportError:
        pass
    finally:
        sys.path[:] = saved
        if this is not None:
            sys.modules["sitecustomize"] = this


def _install(fake_now):
    import datetime as _dt
    import time as _time

    real_time, real_time_ns = _time.time, _time.time_ns
    try:
        target = _time.mktime(_time.strptime(fake_now[:16], "%Y-%m-%dT%H:%M"))
    except ValueError:
        sys.stderr.write(f"FAKE_NOW={fake_now!r}: expected local time like 2026-03-06T23:30\n")
        return
    offset = target - real_time()

    def fake_time():
        return real_time() + offset

    def fake_time_ns():
        return real_time_ns() + int(offset * 1e9)

    def _default(fn):
        def wrapper(secs=None):
            return fn(fake_time() if secs is None else secs)
        wrapper.__name__ = fn.__name__
        return wrapper

    real_localtime = _time.localtime
    real_strftime, real_asctime = _time.strftime, _time.asctime
    _time.time, _time.time_ns = fake_time, fake_time_ns
    _time.localtime = _default(real_localtime)
    _time.gmtime = _default(_time.gmtime)
    _time.ctime = _default(_time.ctime)
    _time.strftime = lambda fmt, t=None: real_strftime(fmt, real_localtime(fake_time()) if t is None else t)
    _time.asctime = lambda t=None: real_asctime(real_localtime(fake_time()) if t is None else t)

    real_datetime, real_date = _dt.datetime, _dt.date

    class _Meta(type):
        # isinstance(x, datetime) must stay true for datetimes made before or outside the patch
        def __instancecheck__(cls, obj):
            return isinstance(obj, cls._real)

        def __subclasscheck__(cls, sub):
            return issubclass(sub, cls._real)

    class FakeDate(real_date, metaclass=_Meta):
        _real = real_date

        @classmethod
        def today(cls):
            return real_date.fromtimestamp(fake_time())

    class FakeDatetime(real_datetime, metaclass=_Meta):
        _real = real_datetime

        @classmethod
        def now(cls, tz=None):
            return real_datetime.fromtimestamp(fake_time(), tz)

        @classmethod
        def today(cls):
            return real_datetime.fromtimestamp(fake_time())

        @classmethod
        def utcnow(cls):
            return real_datetime.fromtimestamp(fake_time(), _dt.timezone.utc).replace(tzinfo=None)

    for fake, name in ((FakeDate, "date"), (FakeDatetime, "datetime")):
        fake.__module__, fake.__name__, fake.__qualname__ = "datetime", name, name
    _dt.date, _dt.datetime = FakeDate, FakeDatetime

    # pickle refers to classes by name, and "datetime.datetime" now names the fake class:
    # pickle real dates through it (the data is the same; unpickling elsewhere gives a real one)
    import copyreg
    copyreg.pickle(real_datetime, lambda d: (FakeDatetime, d.__reduce__()[1]))
    copyreg.pickle(real_date, lambda d: (FakeDate, d.__reduce__()[1]))


_chain_original()
if os.environ.get("FAKE_NOW"):
    _install(os.environ["FAKE_NOW"])
