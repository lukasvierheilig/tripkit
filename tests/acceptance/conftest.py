"""Acceptance tests: every scenario runs against every frontend.

The ``driver`` fixture is parametrized over the frontends, so each scenario
runs once with the CLI and once with the TUI, both against the in-process
backend. This is what keeps the frontends at feature parity: a feature exists
in a frontend when its scenarios pass there.

A scenario that a frontend can't do yet is marked::

    @pytest.mark.planned("tui", release="0.2.0", step="4.3")

Until that release, the scenario is expected to fail there with
``NotImplementedError`` (strict: once it passes, remove the mark). From that
release on the mark no longer applies, so a missing feature fails the tests
and blocks the release.
"""

from collections.abc import AsyncIterator

import pytest
from packaging.version import Version

from tripkit import __version__

from ..conftest import RecordingApp
from .drivers import CliDriver, Driver, TuiDriver

FRONTENDS = ["cli", "tui"]


@pytest.fixture(params=FRONTENDS)
async def driver(request: pytest.FixtureRequest, tui: RecordingApp) -> AsyncIterator[Driver]:
    """A driver for each frontend, talking to the in-process backend."""
    request.getfixturevalue("backend")
    if request.param == "cli":
        yield CliDriver()
    else:
        async with tui.run_test(size=(120, 40)) as pilot:
            yield TuiDriver(pilot)


def release_reached(release: str) -> bool:
    """Whether this version is ``release`` or later (0.2.0.dev0 hasn't reached 0.2.0)."""
    return Version(__version__) >= Version(release)


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    for item in items:
        marks = list(item.iter_markers("planned"))
        if not marks:
            continue
        # Scenarios are parametrized by the `driver` fixture, so they have a callspec.
        assert isinstance(item, pytest.Function), item.nodeid
        frontend = item.callspec.params["driver"]
        for mark in marks:
            planned_for, release = mark.args[0], mark.kwargs["release"]
            if planned_for not in FRONTENDS:
                raise pytest.UsageError(f"{item.nodeid}: unknown frontend {planned_for!r}")
            if planned_for == frontend and not release_reached(release):
                reason = f"{frontend}: planned for {release} (roadmap step {mark.kwargs['step']})"
                item.add_marker(
                    pytest.mark.xfail(raises=NotImplementedError, strict=True, reason=reason)
                )
