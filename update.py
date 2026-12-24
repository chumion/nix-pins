"""Regenerate pins.json from sources.json.

sources.json lists the apps to pin. For each one, this script asks GitHub for
the latest stable release of the app's repository and records the version, the
download URL, and the SHA-256 hash of the release file Nix should fetch.

pins.json is rewritten whole on every run and is never edited by hand. If
anything goes wrong for any app, the script stops with an error before it writes,
so pins.json never holds a wrong or partial result.

Set GITHUB_TOKEN to authenticate the API requests and get a higher rate limit.
"""

import base64
import json
import os
import urllib.request
from pathlib import Path
from typing import TypedDict

SOURCES = Path(__file__).with_name("sources.json")
PINS = Path(__file__).with_name("pins.json")


class Source(TypedDict):
    """One entry of sources.json: where to find an app's release file."""

    # The "owner/repo" whose latest stable release is pinned.
    github: str
    # The release file's name, with "{version}" where the version appears.
    file: str


class Pin(TypedDict):
    """One entry of pins.json, with the arguments Nix's fetchurl takes."""

    # The release tag without a leading "v".
    version: str
    url: str
    # The file's SHA-256 as an SRI string ("sha256-" and base64).
    hash: str


class Asset(TypedDict):
    """A file attached to a GitHub release (the fields used here)."""

    name: str
    browser_download_url: str
    # "sha256:" followed by the hex hash, or None when GitHub has no hash for
    # the file (for example, files uploaded before GitHub began reporting it).
    digest: str | None


class Release(TypedDict):
    """A GitHub release (the fields used here)."""

    tag_name: str
    assets: list[Asset]


def main() -> None:
    # The dict is built completely before anything is written, so one failing
    # app leaves the existing pins.json untouched.
    sources: dict[str, Source] = json.loads(SOURCES.read_text())
    pins = {
        name: pin(latest_release(source["github"]), source["file"])
        for name, source in sources.items()
    }
    PINS.write_text(json.dumps(pins, indent=2) + "\n")


def pin(release: Release, file: str) -> Pin:
    """Build the pin for the file of `release` that `file` names.

    `file` is a file name template, as in `Source`. Raises `LookupError` if the
    release has no such file, which usually means upstream renamed its files,
    and `ValueError` if GitHub reports no SHA-256 for it.
    """
    version = release["tag_name"].removeprefix("v")
    name = file.format(version=version)
    match [found for found in release["assets"] if found["name"] == name]:
        case [found]:
            return Pin(
                version=version,
                url=found["browser_download_url"],
                hash=sri_hash(found),
            )
        case _:
            raise LookupError(f"release {release['tag_name']} has no file {name}")


def sri_hash(asset: Asset) -> str:
    """Convert the SHA-256 GitHub reports for `asset` to the SRI form.

    The hash is taken on trust and the file is not downloaded: when Nix fetches
    the file, it checks the content against this hash. Raises `ValueError` if
    GitHub reports no SHA-256 for the file.
    """
    match (asset["digest"] or "").split(":"):
        case ["sha256", digest]:
            return "sha256-" + base64.b64encode(bytes.fromhex(digest)).decode()
        case _:
            raise ValueError(f"GitHub reports no SHA-256 for {asset['name']}")


def latest_release(repo: str) -> Release:
    """Fetch the latest release of the GitHub repository `repo` ("owner/repo").

    GitHub's latest-release endpoint skips prereleases and drafts. An HTTP error,
    such as an unknown repository or an exhausted rate limit, is raised as is.
    """
    request = urllib.request.Request(
        f"https://api.github.com/repos/{repo}/releases/latest",
        headers=github_headers(),
    )
    with urllib.request.urlopen(request) as response:
        return json.load(response)


def github_headers() -> dict[str, str]:
    """Headers for GitHub API requests, authenticated if GITHUB_TOKEN is set."""
    token = os.environ.get("GITHUB_TOKEN")
    authorization = {"Authorization": f"Bearer {token}"} if token else {}
    return {"Accept": "application/vnd.github+json"} | authorization


if __name__ == "__main__":
    main()
