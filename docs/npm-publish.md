# Publishing `@yaaif/platform-mcp` (Claude / Codex prerequisite)

The Codex plugin does **not** bundle MCP source. Marketplace and `npx`
installs start:

```text
npx -y @yaaif/platform-mcp@1.3.7 --client codex
npx -y @yaaif/platform-mcp@1.3.7 --install --client codex
```

That package is built from
[`yaaif/platform-mcp`](https://github.com/yaaif/platform-mcp).
`@yaaif/platform-mcp@1.3.7` is on the public npm registry
(`npm view @yaaif/platform-mcp version`). Marketplace installs start the
bridge from that pin.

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
