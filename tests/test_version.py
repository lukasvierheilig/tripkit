from importlib.metadata import version

from fastapi.testclient import TestClient
from typer.testing import CliRunner

import tripkit
from tripkit.cli.main import app


def test_version_comes_from_package_metadata() -> None:
    assert tripkit.__version__ == version("tripkit")


def test_cli_prints_version() -> None:
    result = CliRunner().invoke(app, ["--version"])

    assert result.exit_code == 0
    assert result.stdout == f"tripkit {tripkit.__version__}\n"


def test_api_reports_version_in_openapi_docs(api: TestClient) -> None:
    assert api.get("/openapi.json").json()["info"]["version"] == tripkit.__version__
