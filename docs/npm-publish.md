# Publishing `@yaaif/platform-mcp` (Claude / Codex prerequisite)

The GitHub/local Codex plugin does **not** bundle MCP source. Source-managed
installs start:

```text
npx -y @yaaif/platform-mcp@1.7.1 --client codex
npx -y @yaaif/platform-mcp@1.7.1 --install --client codex
```

That package is built from
[`yaaif/platform-mcp`](https://github.com/yaaif/platform-mcp).
Check the exact pin with `npm view @yaaif/platform-mcp@1.7.1 version` before release.
Public OpenAI desktop-only submissions use the bundled runtime produced by
`scripts/package-desktop.py` and require partner allowlisting.

## Publish checklist (npm org access required)

1. Authenticate to npm with publish rights on the `yaaif` scope:

   ```bash
   npm login
   npm whoami
   ```

2. From a platform-mcp checkout:

   ```bash
   npm test
   npm run build
   npm publish --access public
   ```

   Confirm:

   ```bash
   npm view @yaaif/platform-mcp version
   ```

   Confirm that the returned version matches the release you just published.

3. Update the Codex launcher in the shared contract and `plugins/yaaif-platform/.mcp.json` together. Run `scripts/integrations/sync-plugin-content.py` and `scripts/integrations/check-integrations.sh` in the monorepo.

4. Smoke-test the local marketplace, then run `yaaif-doctor`.

Full publish notes:
[`platform-mcp`](https://github.com/yaaif/platform-mcp).

## Local development before npm publish

Point `.mcp.json` (or a local override) at the monorepo build instead of npx:

```json
{
  "mcpServers": {
    "yaaif": {
      "command": "node",
      "args": [
        "/path/to/yaaif-platform/integrations/platform-mcp/dist/cli.js",
        "--client",
        "codex"
      ]
    }
  }
}
```

Build first: `cd integrations/platform-mcp && npm install && npm run build`.
Do not commit a machine-local path to this repository.
