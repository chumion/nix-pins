# nix-pins

Versions and hashes of prebuilt apps that are not in nixpkgs, kept up to date
by a script so that nobody edits them by hand.

Nix only fetches a download whose hash it already knows, and `nix flake update`
can only follow git repositories. GitHub release files have the version in their
names, so a flake cannot follow "the newest release file". Instead, `update.py`
writes the latest version and hash into `pins.json` in this repository, and the
NixOS configuration follows this repository like any other flake input.

## How the configuration uses it

The configuration takes this repository as a non-flake input named `nix-pins`
and passes each entry's `url` and `hash` to `fetchurl`:

```nix
pins = lib.importJSON "${inputs.nix-pins}/pins.json";
```

`nix flake update nix-pins` then moves the configuration to the pinned versions.

## Files

`sources.json` is written by hand. It has one entry per app, keyed by the name
the configuration uses:

```json
{
  "winc": {
    "github": "DEEIX-AI/Winc",
    "file": "Winc-{version}-linux-x64.deb"
  }
}
```

`github` is the owner and name of the repository whose latest stable release
(not a prerelease or draft) is pinned. `file` is the name of the release file,
with `{version}` in place of the version, which is the release tag without a
leading "v".

`pins.json` is generated and must not be edited by hand. Each entry has the
`version`, the download `url` of the file, and its `hash` in the SRI form that
`fetchurl` takes. The hash is the SHA-256 that GitHub reports for the file, so
the script downloads nothing; Nix checks the real file against it when it fetches.

If any app fails (for example, a release no longer has the named file, or GitHub
reports no SHA-256 for it), the script stops with an error and leaves `pins.json`
as it was.

## Adding an app

Add an entry to `sources.json`, run the script, and commit both files. The
configuration also needs a package that reads the new entry.

## Running it

```sh
uv run update.py
```

Set `GITHUB_TOKEN` to authenticate with GitHub and get a higher rate limit. On
NixOS, the Python that uv downloads cannot find the system's CA certificates, so
HTTPS fails unless you also set `SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt`.

Checks:

```sh
uv run pytest
uv run ruff check
uv run ruff format --check
uv run ty check
```
