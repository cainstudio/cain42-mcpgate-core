"""A run that skipped, deselected or lost tests must not look like a full pass."""
import os

MINIMUM = 142  # lower this only together with a reviewed removal of tests
_state = {"deselected": 0, "whole": False}


def pytest_deselected(items):
    _state["deselected"] += len(items)


def pytest_sessionfinish(session, exitstatus):
    if exitstatus != 0 or session.config.option.collectonly:
        return
    reporter = session.config.pluginmanager.get_plugin("terminalreporter")
    skipped = len(reporter.stats.get("skipped", [])) if reporter else 0
    whole = not session.config.args or all(
        os.path.abspath(a) in (str(session.config.rootpath), str(session.config.rootpath / "tests"))
        for a in session.config.args)
    partial = os.environ.get("MCPGATE_ALLOW_SKIPS") == "1"   # a module without its extra is skipped as one item
    lost = whole and not partial and session.testscollected + _state["deselected"] < MINIMUM
    problems = []
    if skipped and os.environ.get("MCPGATE_ALLOW_SKIPS") != "1":
        problems.append(f'{skipped} test(s) skipped; run: pip install -e ".[mcp,signatures,yaml]" (or set MCPGATE_ALLOW_SKIPS=1)')
    if lost:
        problems.append(f"only {session.testscollected} tests collected, expected at least {MINIMUM}")
    if problems:
        session.exitstatus = 1
        _state["problems"] = problems


def pytest_terminal_summary(terminalreporter):
    for text in _state.get("problems", []):
        terminalreporter.write_line("INCOMPLETE: " + text, red=True)
