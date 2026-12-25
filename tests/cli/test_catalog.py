"""CLI tests for browsing challenges."""

from typer.testing import CliRunner

from patchlab.cli import app
from patchlab.core.catalog import CatalogError


def test_list_and_filters() -> None:
    runner = CliRunner()
    result = runner.invoke(app, ["list"])
    assert result.exit_code == 0
    assert "PY-001" in result.output and "PY-005" in result.output

    result = runner.invoke(app, ["list", "--difficulty", "advanced", "--tag", "caching"])
    assert result.exit_code == 0
    assert "PY-005" in result.output and "PY-001" not in result.output


def test_empty_list_and_invalid_filter() -> None:
    runner = CliRunner()
    result = runner.invoke(app, ["list", "--tag", "missing"])
    assert result.exit_code == 0
    assert "No challenges found" in result.output
    result = runner.invoke(app, ["list", "--difficulty", "expert"])
    assert result.exit_code == 2
    assert "Difficulty must be" in result.output


def test_show_details_and_unknown_id() -> None:
    runner = CliRunner()
    result = runner.invoke(app, ["show", "PY-001"])
    assert result.exit_code == 0
    assert "Fix the calculator" in result.output
    assert "Learning objectives" in result.output
    assert "Expected behaviour" in result.output
    assert "Hint levels: 1, 2, 3" in result.output
    result = runner.invoke(app, ["show", "PY-999"])
    assert result.exit_code == 2
    assert "Unknown challenge ID" in result.output


def test_invalid_catalog_is_reported(monkeypatch) -> None:
    def invalid_catalog():
        raise CatalogError("Catalog error in broken")

    monkeypatch.setattr("patchlab.commands.catalog.load_catalog", invalid_catalog)
    result = CliRunner().invoke(app, ["list"])
    assert result.exit_code == 2
    assert "Catalog error in broken" in result.output
