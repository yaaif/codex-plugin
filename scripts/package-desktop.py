#!/usr/bin/env python3
"""Prepare a self-contained OpenAI desktop-only ZIP without changing the local plugin."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "yaaif-platform"


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def smoke(entry: Path, cwd: Path) -> None:
    requests = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
            "protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "desktop-release", "version": "1"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
    ]
    with tempfile.TemporaryDirectory(prefix="yaaif-release-home-") as home:
        # Do not read a developer's login or tenant credentials during a release smoke test.
        env = {k: v for k, v in os.environ.items() if not k.startswith("YAAIF_")}
        env.update(HOME=home, USERPROFILE=home, YAAIF_CODEX_HOME=home)
        process = subprocess.run(["node", str(entry), "--client", "codex"], cwd=cwd, env=env,
                                 input="".join(json.dumps(x) + "\n" for x in requests),
                                 capture_output=True, text=True, check=True, timeout=45)
    responses = {x.get("id"): x for line in process.stdout.splitlines() if line.strip() for x in [json.loads(line)]}
    if responses[1]["result"]["serverInfo"]["name"] != "yaaif-codex":
        raise RuntimeError("bundled bridge has the wrong client identity")
    tools = {t["name"] for t in responses[2]["result"]["tools"]}
    if not {"yaaif_login", "yaaif_doctor", "yaaif_whoami"} <= tools:
        raise RuntimeError("bundled bridge did not expose required tools")


def package(output: Path, runtime_dir: Path | None = None) -> None:
    contract = load(ROOT / "plugin-contract.json")
    pin = contract.get("launcherPackages", {}).get("codex", contract["mcpPackage"])
    manifest = load(PLUGIN / ".codex-plugin" / "plugin.json")
    version = contract["pluginVersions"]["codex"]
    if manifest["version"] != version:
        raise ValueError("plugin version does not match contract")
    with tempfile.TemporaryDirectory(prefix="yaaif-desktop-plugin-") as tmp:
        stage = Path(tmp)
        for name in ("assets", "skills"):
            shutil.copytree(PLUGIN / name, stage / name, symlinks=True)
        for path in (PLUGIN / "AGENTS.md", ROOT / "LICENSE"):
            shutil.copy2(path, stage / path.name)
        (stage / "README.md").write_text("""# YAAIF Platform (desktop only)

Publisher: BeezLabs US Inc. Author: Karthikeyan Venkatesan (kn@beezlabs.com).

Requires Node.js 20+ and an authorized YAAIF account. The bundled local MCP bridge
connects to the platform selected by the user; login/session state is stored locally
under the Codex client profile. It is not a hosted MCP service and is not intended
for remote-agent execution. Start with the bundled yaaif-login and yaaif-doctor
skills. Review and approve changes before applying them.

Support and source: https://github.com/yaaif/codex-plugin
""", encoding="utf-8")
        server = stage / "server"
        if runtime_dir is not None:
            # For offline candidate testing only. The release workflow installs the registry pin.
            shutil.copytree(runtime_dir, server, symlinks=True)
        else:
            server.mkdir()
            write(server / "package.json", {"name": "yaaif-desktop-runtime", "private": True})
            subprocess.run(["npm", "install", "--prefix", str(server), "--omit=dev",
                            "--ignore-scripts", "--no-bin-links", "--no-audit", "--no-fund",
                            "--save-exact", "--registry=https://registry.npmjs.org", pin], check=True)
            subprocess.run(["npm", "audit", "--prefix", str(server), "--omit=dev", "--audit-level=high", "--registry=https://registry.npmjs.org"], check=True)

        relative = "server/node_modules/@yaaif/platform-mcp/dist/cli.js"
        entry = stage / relative
        installed = load(entry.parents[1] / "package.json")
        if f'{installed["name"]}@{installed["version"]}' != pin:
            raise ValueError("runtime package does not match the Codex launcher pin")
        if not entry.is_file():
            raise ValueError("runtime CLI entry missing")
        # Portable manifest for marketplace upload; source repo keeps its Codex-specific manifest.
        portable = {key: manifest[key] for key in ("name", "version", "description", "author",
                    "homepage", "repository", "license", "keywords")}
        portable["$schema"] = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
        portable["extensions"] = {"com.openai": {"interface": manifest["interface"],
                                                 "requires_local_executor": True}}
        write(stage / "plugin.json", portable)
        write(stage / "mcp.json", {"mcpServers": {"yaaif": {
            "type": "stdio", "command": "node", "args": ["${PLUGIN_ROOT}/" + relative, "--client", "codex"],
            "cwd": "${PLUGIN_ROOT}"}}})
        files = sorted(stage.rglob("*"))
        if any(p.is_symlink() for p in files):
            raise ValueError("symlinks are not allowed in the submission package")
        smoke(entry, stage)
        output.parent.mkdir(parents=True, exist_ok=True)
        # Preserve modes (e.g. the open package's Linux helper).
        with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
            for path in files:
                if path.is_file():
                    archive.write(path, path.relative_to(stage).as_posix())
        print(f"Prepared {output} (desktop-only; requires Node.js 20+ and partner approval)")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--runtime-dir", type=Path, help="offline candidate runtime directory (not for public submission)")
    args = parser.parse_args()
    package(args.output.resolve(), args.runtime_dir.resolve() if args.runtime_dir else None)


if __name__ == "__main__":
    main()
