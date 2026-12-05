from importlib.metadata import version

from fastapi.testclient import TestClient

import tripkit


def test_version_comes_from_package_metadata() -> None:
    assert tripkit.__version__ == version("tripkit")


def test_api_reports_version_in_openapi_docs(api: TestClient) -> None:
    assert api.get("/openapi.json").json()["info"]["version"] == tripkit.__version__
