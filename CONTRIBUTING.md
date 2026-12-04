# Contributing

Thanks for helping. This repo is the client kit (Python SDK, stdio bridge and offline verifier). The LogicMem service itself isn't here.

## Setup

```bash
git clone https://github.com/LogicMem/LogicMem-mcp-.git
cd LogicMem-mcp-
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest
ruff check src tests
```

The tests run offline. They don't need a key and never call the live service.

## Pull requests

1. Branch from `main`.
2. Add or update a test for any code change.
3. Keep docs accurate: every example must run, and every claim must match what the service does today.
4. Open a pull request and describe what changed and how you checked it.

## Ideas we'd welcome

- Client examples for more MCP hosts
- Framework integrations (LangChain, LlamaIndex, CrewAI and similar)
- SDKs in other languages
- Better tooling around receipts and offline checks

## Issues

Use GitHub Issues for bugs and feature requests. For security problems, follow [SECURITY.md](SECURITY.md) instead of opening an issue.

## License

By contributing, you agree your contributions are licensed under the MIT License.
