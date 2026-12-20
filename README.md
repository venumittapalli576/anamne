# ANAMNE

> Local-first memory for Claude, Cursor, Cline and any other MCP-compatible
> AI tool. Tell it something once; every later session can look it up.

[![PyPI](https://img.shields.io/pypi/v/anamne.svg)](https://pypi.org/project/anamne/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://python.org)
[![MCP Compatible](https://img.shields.io/badge/MCP-compatible-purple.svg)](https://modelcontextprotocol.io)
[![CI](https://github.com/venumittapalli576/anamne/actions/workflows/ci.yml/badge.svg)](https://github.com/venumittapalli576/anamne/actions/workflows/ci.yml)

> **About this project:** Personal open-source project, released under the MIT
> license. **Not a commercial product, not for sale, not seeking compensation.**
> Bug reports and PRs are welcome; support is best-effort and provided on the
> maintainer's own time. No service-level agreement is implied.

**Contents:** [What it does](#what-it-does) ·
[Quick start](#quick-start) · [Demo](#demo) ·
[Connect it to your AI tool](#connect-it-to-your-ai-tool-mcp) ·
[Commands](#commands) · [How it works](#how-it-works) ·
[Limitations](#honest-limitations)

---

## What it does

AI tools forget you between sessions. Every new chat starts from zero:
what you're building, what you decided last week, how you like things done.

ANAMNE is a small memory store that lives on your machine (SQLite +
ChromaDB under `~/.anamne/`) and that any MCP-compatible AI tool can read
from and write to. You can use it in three ways:

- **From the terminal:** `anamne remember "..."`, then
  `anamne search "..."` later. Search is semantic, so a question finds a
  fact even when it shares no words with it.
- **From your AI tool:** `anamne mcp-server` exposes the same memory as
  MCP tools (`remember`, `search_facts`, `ask_why`, and more), so Claude,
  Cursor or Cline can save and recall facts on their own.
- **From your git history:** `anamne index <repo>` uses an LLM to pull the
  *why* behind past commits into a searchable decision log.

Capturing and searching facts runs fully locally, with no API key. Only the
commands that call an LLM (`ask`, `index`, `sync`, `import-web`,
`import-chat`, `consolidate`, `watch`, `remember --auto-tag` and
`capture-clipboard --distill`) need an Anthropic or Gemini key.

---

## Quick start

Requires **Python 3.12+**.

```bash
pip install anamne
```

Save a few facts and search them. No API key needed for this part:

```bash
anamne remember "I always use pytest, not unittest" --tag testing
anamne search "what test framework do I use?"
anamne status
```

The first command that embeds text downloads ChromaDB's default local
embedding model (all-MiniLM-L6-v2) into `~/.cache/chroma`, so it's slow once.

To use the LLM-backed commands (`ask`, `index` and friends), add **one**
key to a `.env` file in your working directory or in `~/.anamne/.env`, or
run the setup wizard, which writes it for you:

```bash
# .env  (first non-empty key wins; never commit this file)
ANTHROPIC_API_KEY=...   # Claude Sonnet 4.6, paid
GEMINI_API_KEY=...      # Gemini 2.5 Flash Lite, free tier
```

```bash
anamne init              # interactive: picks a model, writes .env, can index the current repo
anamne ask "why did we pick our database?"
```

Data lives in `~/.anamne/` by default. Set `DATA_DIR=/some/path` to keep a
separate store (handy for trying it out). `anamne doctor` checks the
install, key and store in one go.

> **Version note:** PyPI currently has **v1.1.0**. This README describes
> **v1.2.0** (in this repo), which adds `anamne bench` and a 22nd MCP tool,
> `benchmark_recall`. Until v1.2.0 is on PyPI, install from source to get them:
>
> ```bash
> git clone https://github.com/venumittapalli576/anamne
> cd anamne && pip install -e ".[dev]"
> ```

---

## Demo

A real session on v1.2.0, captured from a fresh store (`DATA_DIR=/tmp/w/d3`)
with no API key set; only blank lines and terminal line-wrapping were
trimmed. Each question is worded differently from the fact it finds:

```text
$ anamne remember "I always use pytest, not unittest" --tag python --tag testing
Remembered (efc1c6cdc9bb): I always use pytest, not unittest
  tags: python, testing
$ anamne remember "We picked Postgres because we need concurrent writes" --tag db
Remembered (2980a71adae2): We picked Postgres because we need concurrent writes
  tags: db
$ anamne remember "Deploys go out on Tuesdays and Thursdays, never Fridays" --tag ops
Remembered (a5f72fd0ca5a): Deploys go out on Tuesdays and Thursdays, never Fridays
  tags: ops
$ anamne working "debugging the flaky login test" --ttl 90
Added (03d95cfe4ec5, expires in 90m): debugging the flaky login test

$ anamne search "when do we ship to production?" -n 1
1 result(s) for 'when do we ship to production?':
  a5f72fd0ca5a  Deploys go out on Tuesdays and Thursdays, never Fridays  (ops)

$ anamne search "which database did we choose?" -n 1
1 result(s) for 'which database did we choose?':
  2980a71adae2  We picked Postgres because we need concurrent writes  (db)

$ anamne search "what test framework do I use?" -n 1
1 result(s) for 'what test framework do I use?':
  efc1c6cdc9bb  I always use pytest, not unittest  (python, testing)

$ anamne status
                           anamne Status
┌────────────────────┬─────────────────────────────────────────────┐
│  Episodic memory   │  0 decisions                                │
│  Scratchpad facts  │  3 facts  (3 embedded for semantic search)  │
│  Working memory    │  1 active notes                             │
│  Status            │  ready                                      │
│  Indexed repos     │  none                                       │
│  Data dir          │  /tmp/w/d3                                  │
│  Model             │  (not set)                                  │
│  Provider          │  none                                       │
│  API key           │  missing                                    │
│  Top tags          │  ops:1  db:1  python:1  testing:1           │
└────────────────────┴─────────────────────────────────────────────┘
```

### Does retrieval actually work? (`anamne bench`, v1.2.0)

Three facts is an easy test. ANAMNE ships a reproducible benchmark: it
builds a throwaway store with 48 personal-style facts and asks 32 labelled
natural-language questions ("what testing framework do I use?"), comparing
three retrieval strategies. Your real memory is not touched. This is the
output of `anamne bench` on a Linux container, no API key:

```text
ANAMNE retrieval benchmark  anamne-personal-memory-v1 v1.0.0
48 facts | 32 queries | k=5 | local ONNX MiniLM (no API key)

┏━━━━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━┳━━━━━━━━━┳━━━━━━━━━━┳━━━━━━━━━━┓
┃  Strategy   ┃  recall@5  ┃  hit@1  ┃  MRR@5  ┃  p50 ms  ┃  p95 ms  ┃
┡━━━━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━╇━━━━━━━━━╇━━━━━━━━━━╇━━━━━━━━━━┩
│  substring  │        0%  │     0%  │   0.00  │     0.2  │     0.4  │
│  semantic   │       97%  │    91%  │   0.94  │   218.6  │   253.8  │
│  hybrid *   │       97%  │    91%  │   0.94  │   212.7  │   244.0  │
└─────────────┴────────────┴─────────┴─────────┴──────────┴──────────┘
```

- **substring** is a literal `LIKE '%query%'` match. It scores 0% because
  real questions almost never repeat the stored fact's wording. It's the
  floor the embeddings have to clear.
- **hybrid** (substring + semantic, re-ranked by ACT-R activation) is what
  `anamne search` and the MCP tools use.
- Recall numbers are deterministic for the bundled MiniLM embedder; latency
  depends on your machine.

```bash
anamne bench             # comparison table
anamne bench --by-type   # recall broken down by query type
anamne bench --json      # machine-readable
```

Your AI can run the same benchmark over MCP with the `benchmark_recall` tool.

---

## Connect it to your AI tool (MCP)

`anamne mcp-config` prints a ready-to-paste config that launches
`anamne mcp-server` from your install:

```bash
anamne mcp-config                    # Claude Code snippet
anamne mcp-config --apply            # merge it into ~/.claude.json
anamne mcp-config --client cursor    # or: --client cline
```

```json
{
  "mcpServers": {
    "anamne": {
      "command": "/path/to/your/venv/bin/anamne",
      "args": ["mcp-server"]
    }
  }
}
```

Restart your client and it gets 22 tools (`anamne tools` lists them), among
them `remember`, `search_facts`, `list_facts`, `ask_why`,
`working_memory_add`, `promote_working` and `benchmark_recall`. From then on
the same memory is shared by every MCP client you connect, and across
machines if you sync `~/.anamne/`.

### MCP troubleshooting

- **The client connected but no anamne tools appear.** The MCP server runs
  as a subprocess of your client. Check `anamne --version` (v1.0.2 or later;
  earlier versions refused to start without an API key), then run
  `anamne tools`. If it lists the tools, the server is healthy and the
  client needs a restart.
- **`anamne` resolves to an old version.** Run `pip install --upgrade anamne`
  (or `pip install -e .` from a clone). The path written by
  `mcp-config --apply` is fixed at the moment you ran it, so re-run it after
  moving or recreating your environment.
- **Episodic recall returns nothing.** `anamne status` shows
  `Episodic memory: 0 decisions` until you run `anamne index <repo>`.
- **Test the integration without restarting your client.** From a clone,
  `pytest tests/test_mcp_integration.py -v` spawns `anamne mcp-server` and
  does a real MCP `initialize` + `tools/list` handshake, the same path your
  client uses. (Two of its three tests also call an LLM and are skipped
  without an API key.)

---

## Commands

The five you'll use most:

```bash
anamne remember "..."     # save a durable fact (add --tag, or --auto-tag with a key)
anamne journal  "..."     # save a dated entry, tagged "journal"
anamne search   "..."     # semantic + substring search, no LLM, no key
anamne ask      "..."     # answer from all three layers with citations (needs a key)
anamne mcp-server         # serve the memory to Claude / Cursor / Cline
```

Everything else, by group (`anamne <command> --help` for details; the
stable v1.x surface is listed in [STABLE.md](STABLE.md)):

| Group | Commands |
|---|---|
| Capture | `remember`, `journal`, `working`, `import-web`*, `import-chat`*, `capture-clipboard` |
| Recall | `search`, `search-working`, `ask`* |
| Manage | `facts`, `info`, `edit`, `history`, `tag`, `tags`, `tag-rename`, `pin`, `unpin`, `forget`, `forget-tag`, `prune`, `dedupe`, `consolidate`*, `watch`* (periodic consolidation), `clear` |
| Git history | `index`*, `sync`* |
| Inspect | `status`, `stats`, `doctor`, `bench` |
| Backup | `export`, `import-memory`, `backup` |
| Interfaces | `mcp-server`, `mcp-config`, `tools`, `shell`, `ui` (local web dashboard) |

\* calls an LLM, so needs `ANTHROPIC_API_KEY` or `GEMINI_API_KEY`.

---

## How it works

ANAMNE keeps three layers, borrowed from the LIGHT memory framework:

| Layer | What it stores | How it ages |
|---|---|---|
| **Episodic** | Decisions extracted from git commits (`anamne index`) | Bi-temporal: a decision can be superseded (`valid_until`) |
| **Scratchpad** | Durable facts you saved | ACT-R activation: recency × frequency of retrieval |
| **Working** | Short-lived session notes | Expires after a TTL (60 minutes by default) |

- **Ranking.** Every time a fact is retrieved it's logged, and its ACT-R
  activation is computed as `A = ln(Σ t_j^-d)` with `d = 0.5`, where `t_j`
  is the time since each past retrieval. Facts you use often and recently
  rank higher. `anamne info <id>` shows a fact's activation.
- **Answering.** `anamne ask` pulls candidates from all three layers. The
  top three episodic decisions go to the LLM verbatim; lower-ranked ones are
  first compressed into a short summary, which keeps the prompt bounded
  (the idea behind the Agent Cognitive Compressor paper).
- **Storage.** One SQLite database plus a ChromaDB collection per layer,
  all under your data directory. No server, no telemetry.

The "brain-inspired" framing is a metaphor grounded in cognitive-architecture
research, not a neuroscience claim.

---

## Honest limitations

- **Answers are only as good as what you capture.** Vague memories give
  vague answers.
- **Indexing a large repo costs money** on paid APIs, since each commit is
  sent to the LLM (Gemini's free tier works within its rate limits).
- **MCP only helps in MCP-aware clients** (Claude Code, Cursor, Cline and a
  few others).
- **This is a personal project.** Bug reports may sit for a while. It's not
  production infrastructure.

---

## Why not Mem0 / Supermemory / MemGPT?

Those are SDKs for developers building memory into their own products, and
typically run against a backend service. ANAMNE is for one person who uses
AI tools every day.

| | ANAMNE | Hosted memory SDKs |
|---|---|---|
| Where the data lives | Your machine | Usually their backend |
| Hosting required | None (SQLite + ChromaDB) | Usually |
| MCP-native | Yes (22 tools) | Varies |
| Target user | An individual | Product builders |

If you want a memory layer for your product, use one of those. If you want a
memory layer for yourself, try ANAMNE.

---

## Research grounding

- **LIGHT**: *Beyond a Million Tokens: Benchmarking and Enhancing Long-Term
  Memory in LLMs* ([arXiv 2510.27246](https://arxiv.org/abs/2510.27246)).
  Episodic memory, working memory and a scratchpad of salient facts.
- **ACT-R**: Anderson & Lebiere, *The Atomic Components of Thought* (1998).
  The base-level activation formula used for ranking.
- **Agent Cognitive Compressor**: *AI Agents Need Memory Control Over More
  Context* ([arXiv 2601.11653](https://arxiv.org/abs/2601.11653)). A
  bounded internal state instead of ever-growing transcript replay.
- **Lore**: *Repurposing Git Commit Messages as a Structured Knowledge
  Protocol for AI Coding Agents* ([arXiv 2603.15566](https://arxiv.org/abs/2603.15566)).
  Commit messages as records of the reasoning behind a change.

---

## Development

```bash
git clone https://github.com/venumittapalli576/anamne
cd anamne && pip install -e ".[dev]"
pytest
```

The suite runs without an API key; the two MCP tests that call an LLM are
skipped unless `ANTHROPIC_API_KEY` or `GEMINI_API_KEY` is set.

## License

MIT. Bring your own key. Zero telemetry.

## Maintainer notes

Pushing a `vX.Y.Z` tag publishes to PyPI through Trusted Publishing
(`.github/workflows/publish.yml`, environment `pypi`):

```bash
git tag v1.2.0 && git push origin v1.2.0
```
