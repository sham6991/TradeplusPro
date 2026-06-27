from __future__ import annotations

from tools.devils_audit import duplicate_fastapi_apps, module_reality


def test_module_reality_matrix_has_no_missing_claimed_modules() -> None:
    result = module_reality()
    modules = result["modules"]

    assert len(modules) >= 10
    assert duplicate_fastapi_apps() == ["backend/main.py"]
    for module in modules:
        assert module["service_file_exists"], module["name"]
        assert module["registered_in_service_container"], module["name"]
        assert module["api_route_file_exists"], module["name"]
        assert module["route_included"], module["name"]
        assert module["tests"], module["name"]
        assert module["classification"] != "MISSING", module["name"]
        assert module["classification"] != "PLACEHOLDER_IMPLEMENTATION", module["name"]

