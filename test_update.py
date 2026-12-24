import pytest

from update import Asset, Release, pin

# Two files of one release, as GitHub describes them. The digest of `DEB` is the
# SHA-256 that GitHub reports for the real Winc 0.3.1030 file.
DEB = Asset(
    name="Winc-0.3.1030-linux-x64.deb",
    browser_download_url="https://github.com/DEEIX-AI/Winc/releases/download/v0.3.1030/Winc-0.3.1030-linux-x64.deb",
    digest="sha256:d3bd7152f02a095991e82f4c2e5d34e9ee9a87e4f72deaa2c75bd92ee93e6efd",
)
APPIMAGE = Asset(
    name="Winc-0.3.1030-linux-x64.AppImage",
    browser_download_url="https://github.com/DEEIX-AI/Winc/releases/download/v0.3.1030/Winc-0.3.1030-linux-x64.AppImage",
    digest="sha256:86aa46def0a4ec8c36ff4d3d8373cfdd22fea61ac9e1253ec86d2ec4ab9bd4e4",
)
FILE = "Winc-{version}-linux-x64.deb"


def release(*assets: Asset) -> Release:
    return Release(tag_name="v0.3.1030", assets=list(assets))


def test_pins_the_named_file_with_the_hash_nix_expects() -> None:
    assert pin(release(APPIMAGE, DEB), FILE) == {
        "version": "0.3.1030",
        "url": DEB["browser_download_url"],
        "hash": "sha256-071xUvAqCVmR6C9MLl006e6ah+T3Leqix1vZLuk+bv0=",
    }


def test_refuses_a_release_without_the_named_file() -> None:
    with pytest.raises(LookupError):
        pin(release(APPIMAGE), FILE)


def test_refuses_a_file_without_a_sha256() -> None:
    with pytest.raises(ValueError):
        pin(release(DEB | {"digest": None}), FILE)
