# SPDX-License-Identifier: MPL-2.0

import subprocess
import sys
import textwrap

import pytest

from .util import IS_FREETHREADING

# Each scenario runs in a child process so that a crash fails the test
# instead of killing the test runner. The child mutates a container from
# other threads while the main thread serializes it.
CHILD = textwrap.dedent(
    """
    import dataclasses
    import sys
    import threading
    import time

    import xorjson

    assert not sys._is_gil_enabled()

    scenario = sys.argv[1]
    option = {
        "sort": xorjson.OPT_SORT_KEYS,
        "nonstr": xorjson.OPT_NON_STR_KEYS,
        "nonstr_sort": xorjson.OPT_NON_STR_KEYS | xorjson.OPT_SORT_KEYS,
    }.get(scenario, 0)

    @dataclasses.dataclass
    class Record:
        a: int = 1

    if scenario == "list":
        target = []

        def mutate(i):
            target.append("v" * (i % 50) + str(i))
            if len(target) > 64:
                del target[: len(target) // 2]

    elif scenario == "nested":
        target = [{"a": [1, 2]}]

        def mutate(i):
            target[0] = {"k" + str(i % 16): ["x" * (i % 30), i]}
            if i % 7 == 0:
                target.append([str(i)])
            if len(target) > 32:
                del target[1:]

    elif scenario == "dataclass":
        target = Record()

        def mutate(i):
            setattr(target, "k" + str(i % 64), "v" * (i % 50))
            if i % 3 == 0:
                vars(target).pop("k" + str((i * 7) % 64), None)

    else:
        target = {}

        def mutate(i):
            target["k" + str(i % 64)] = "v" * (i % 50)
            if i % 3 == 0:
                target.pop("k" + str((i * 7) % 64), None)
            if scenario.startswith("nonstr"):
                target[i % 16] = i
            if i % 1000 == 0:
                target.clear()

    stop = threading.Event()

    def mutator():
        i = 0
        while not stop.is_set():
            mutate(i)
            i += 1

    threads = [threading.Thread(target=mutator) for _ in range(2)]
    for thread in threads:
        thread.start()
    deadline = time.monotonic() + 1.0
    try:
        while time.monotonic() < deadline:
            for _ in range(100):
                xorjson.loads(xorjson.dumps(target, option=option))
    finally:
        stop.set()
        for thread in threads:
            thread.join()
    print("ok")
    """
)


@pytest.mark.skipif(not IS_FREETHREADING, reason="requires free-threaded Python")
@pytest.mark.parametrize(
    "scenario",
    ["list", "nested", "dict", "sort", "nonstr", "nonstr_sort", "dataclass"],
)
def test_dumps_while_other_threads_mutate(scenario):
    result = subprocess.run(
        [sys.executable, "-c", CHILD, scenario],
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.strip() == "ok"
