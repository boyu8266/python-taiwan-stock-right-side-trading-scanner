"""Smoke tests for project scaffolding."""

import importlib


def test_scaffold_provides_cli_main() -> None:
    module = importlib.import_module("scanner.cli")
    assert callable(module.main)
