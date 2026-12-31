"""Prepare release notes and the PyPI-backed MCP Registry manifest."""

import argparse
import json
import re
from pathlib import Path

from changelog_section import release_section, sections

REPOSITORY = "lycorp-jp/awx-mcp"
MCP_SERVER_NAME = f"io.github.{REPOSITORY}"
REGISTRY_SCHEMA = (
    "https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json"
)


def registry_manifest(version: str) -> dict:
    """Describe how a client can start the public PyPI package over stdio."""
    return {
        "$schema": REGISTRY_SCHEMA,
        "name": MCP_SERVER_NAME,
        "title": "AWX MCP Server",
        "description": "Use AWX from an MCP client with your own AWX permissions.",
        "version": version,
        "repository": {"url": f"https://github.com/{REPOSITORY}", "source": "github"},
        "websiteUrl": f"https://github.com/{REPOSITORY}",
        "packages": [
            {
                "registryType": "pypi",
                "identifier": "awx-mcp",
                "version": version,
                "runtimeHint": "uvx",
                "transport": {"type": "stdio"},
                "environmentVariables": [
                    {
                        "name": "ANSIBLE_BASE_URL",
                        "description": "AWX base URL, for example https://awx.example.com/.",
                        "isRequired": True,
                        "format": "string",
                    },
                    {
                        "name": "ANSIBLE_TOKEN",
                        "description": "AWX personal access token for this server.",
                        "isRequired": True,
                        "isSecret": True,
                        "format": "string",
                    },
                ],
            }
        ],
    }


def prepare(root: Path, tag: str, repository: str) -> str:
    if repository != REPOSITORY:
        raise ValueError(
            "Publishing upstream identity is restricted to lycorp-jp/awx-mcp."
        )
    if not re.fullmatch(r"v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)", tag):
        raise ValueError(
            "Release tag must be stable SemVer vMAJOR.MINOR.PATCH "
            "with no leading zeros."
        )
    version = tag[1:]
    project = re.search(
        r"^\[project\]\s*\n(.*?)(?=^\[|\Z)",
        (root / "pyproject.toml").read_text(),
        re.MULTILINE | re.DOTALL,
    )
    metadata = project[1] if project else ""
    package_version = re.search(r'^version\s*=\s*"([^"]+)"', metadata, re.MULTILINE)
    if not package_version or package_version[1] != version:
        raise ValueError(f"Tag {tag} does not match pyproject.toml version.")
    if not re.search(r'^name\s*=\s*"awx-mcp"\s*$', metadata, re.MULTILINE):
        raise ValueError("The PyPI distribution name must be awx-mcp.")
    changelog = (root / "CHANGELOG.md").read_text()
    entries = sections(changelog)
    released = [entry[0] for entry in entries if entry[0] != "Unreleased"]
    if not released or released[0] != version:
        raise ValueError("Tag must match the newest changelog release.")
    for name, _, body in entries:
        if name == "Unreleased":
            body = re.split(r"^\[[^\]]+\]:", body, maxsplit=1, flags=re.MULTILINE)[0]
            if any(
                line.strip() and not line.startswith("#") for line in body.splitlines()
            ):
                raise ValueError(
                    "Unreleased contains changes. Cut a dated release before tagging."
                )
    readme = (root / "README.md").read_text(encoding="utf-8")
    if f"<!-- mcp-name: {MCP_SERVER_NAME} -->" not in readme:
        raise ValueError(f"README.md must include mcp-name: {MCP_SERVER_NAME}.")
    return release_section(changelog, version)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tag")
    parser.add_argument(
        "--root", type=Path, default=Path(__file__).resolve().parents[1]
    )
    parser.add_argument("--repository", required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    try:
        notes = prepare(args.root, args.tag, args.repository)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Release preparation failed: {exc}\n")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "release-notes.md").write_text(notes)
    manifest = registry_manifest(args.tag[1:])
    (args.output_dir / "server.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Validated release {args.tag}.")


if __name__ == "__main__":
    main()
