import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("bump_asset_versions", ROOT / "scripts" / "bump_asset_versions.py")
bump = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bump)


def test_index_links_assets_with_current_content_hash():
    html = (ROOT / "frontend" / "index.html").read_text(encoding="utf-8")
    for name in bump.ASSETS:
        expected = f"{name}?v={bump.asset_version(name)}"
        assert expected in html, (
            f"frontend/index.html links a stale {name}; run `python scripts/bump_asset_versions.py`"
        )


def test_stamp_replaces_existing_version():
    html = '<link href="style.css?v=deadbeef00"><script src="script.js"></script>'
    stamped = bump.stamp(html)
    assert f'style.css?v={bump.asset_version("style.css")}"' in stamped
    assert f'script.js?v={bump.asset_version("script.js")}"' in stamped
    assert "deadbeef00" not in stamped
