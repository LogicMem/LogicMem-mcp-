# Quickstart: your first tamper-evident record

Goal: connect an agent, store a note, hand it to a second agent, and re-check the record. About five minutes.

## 1. Get a key

Create a free account at [logicmem.io/signup](https://logicmem.io/signup), confirm your email, and copy the key from your dashboard. It starts with `lm_`. Keep it out of git.

## 2. Pick a path

**A. No code: connect your MCP client.** Add a remote (streamable HTTP) MCP server with URL `https://mcp.logicmem.io/mcp` and header `Authorization: Bearer lm_YOUR_API_KEY`. See the [README](../README.md#connect-an-agent-no-install-needed) for a config example and the handoff test.

**B. Python.** Needs Python 3.11 or later.

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install git+https://github.com/LogicMem/LogicMem-mcp-.git
export LOGICMEM_API_KEY="lm_YOUR_API_KEY"
```

Save this as `quickstart.py`:

```python
import os
from logicmem import LogicMem, A2AClient, AuditChain

key = os.environ["LOGICMEM_API_KEY"]
memory = LogicMem(api_key=key)

# 1. Store a note. It goes on your workspace's audit record.
saved = memory.log(
    text="Handoff test: the deploy freeze starts Friday.",
    category="task",
    importance=8,
    agent_id="planner",
)
print("Stored entry", saved["entry_id"])

# 2. Find it again.
for hit in memory.recall(query="deploy freeze", limit=3):
    print("Found:", hit["text"])

# 3. Hand a note from one agent to another.
A2AClient(api_key=key, agent_id="researcher").share(
    text="Handoff test: the Q3 report is due Friday.", category="task"
)
for note in A2AClient(api_key=key, agent_id="executor").sync():
    print(note["agent_id"], "shared:", note["text"])

# 4. Re-check the record. Keep head_hash somewhere outside LogicMem.
check = AuditChain(memory).verify()
print("Chain valid:", check["chain_valid"], "| head:", check["head_hash"])
```

Run it:

```bash
python quickstart.py
```

You should see the stored entry ID, the note you just saved, the share from `researcher`, and `Chain valid: True`. Search results depend on what is already in your workspace.

## 3. Clean up (optional)

Test notes can be removed with the `logicframe_data_delete_request` MCP tool, passing the `entry_id` values. The audit record keeps the fact that a delete happened.

## Next

- [MCP reference](MCP-PROTOCOL.md)
- [Agent-to-agent sharing](A2A-PROTOCOL.md)
- [Security](SECURITY.md)
- [Examples](EXAMPLES.md)
