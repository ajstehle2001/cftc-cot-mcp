# Five decisions that separate a production MCP server from the quickstart

Most MCP tutorials show you a `@tool` decorator and a `hello_world` function, then stop. That gets you a toy. Shipping a server an autonomous agent can actually depend on is a different exercise — because the caller isn't a careful human, it's a language model that will hand you malformed input, and the thing runs unattended.

I recently built one over real data: a server exposing CFTC Commitments of Traders (COT) positioning as tools any agent can call. Here are the five decisions that didn't come from the quickstart.

## 1. Read-only by construction, not by convention

The tools only read, so the connection opens read-only:

```python
sqlite3.connect(f"file:{path}?mode=ro", uri=True)
```

A comment saying "don't write here" is a hope. `mode=ro` is a guarantee: a bug in a tool *cannot* mutate the source. When an agent calls your code in a loop with nobody watching, the difference between a convention and a guarantee is the whole game.

## 2. Configuration, not hardcoding

The database path and table name come from the environment, never the source:

```python
DB_PATH = os.environ.get("COT_DB_PATH", "cot.db")
```

No deployment path — or private directory layout — ends up in a public repo. And the same file runs as a local stdio server and a networked service without editing a line.

## 3. The model is an untrusted caller

An LLM will eventually pass you `last_n = 1000000` or a date like `11/03/2026`. So every tool validates and clamps:

- dates are regex-checked against `YYYY-MM-DD` before they touch a query
- `last_n` and `lookback` are clamped, so no single call can scan the whole table
- the table name is whitelisted against `[A-Za-z_][A-Za-z0-9_]*`

Treat tool arguments the way you'd treat form input from a stranger — because that's what they are.

## 4. Keep the data out of the public repo

The database behind this server holds a real position. The repo is public. Those facts get reconciled deliberately:

- the `.db` file and `.env` are gitignored — read at runtime, never shipped
- the test suite builds its own throwaway SQLite fixture with synthetic rows

The repo proves the *method* without leaking a byte of the actual data. Anyone can clone it and run the full suite with zero setup.

## 5. One server, two transports

Agents reach MCP servers two ways: stdio and streamable HTTP. You don't need two codebases:

```python
mcp.run(transport=os.environ.get("MCP_TRANSPORT", "stdio"))
```

Default to stdio so local clients and tests work untouched; flip one env var to serve HTTP under a process manager. And when you go HTTP: localhost by default — an unauthenticated MCP server on the public internet is a footgun, so remote access goes behind a reverse proxy with TLS and a token.

## The takeaway

None of these five are hard. None are in the quickstart. But together they're the line between a demo that impresses in a screenshot and a server an agent can lean on at 3am with nobody watching.

Code: github.com/ajstehle2001/cftc-cot-mcp
