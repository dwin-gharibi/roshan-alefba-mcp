# Examples

Small, dependency-light scripts for exploring the server.

## `inspect_server.py`

Prints the static service catalog and every registered MCP tool (with its
parameters). Makes **no** network calls.

```bash
python examples/inspect_server.py
```

## Smoke test

A stricter offline check (asserts descriptions + `instance` params, non-zero
exit on problems) lives at [`../scripts/smoke_test.py`](../scripts/smoke_test.py):

```bash
python scripts/smoke_test.py
```

## Calling a tool against a real Alefba instance

Configure an instance (see the top-level README for all options) and run the
server over stdio, then connect from any MCP client:

```bash
export ROSHAN_ALEFBA_BASE_URL="https://alefba.roshan-ai.ir"
export ROSHAN_ALEFBA_TOKEN="your-token"
python -m roshan_alefba_mcp --transport stdio
```

Example tool call (arguments an MCP client would send to `alefba_read_document`):

```json
{
  "document_url": "https://example.com/scan.pdf",
  "type": "general",
  "fix_orientation": true,
  "word_positions": false,
  "wait": true,
  "priority": 1
}
```
