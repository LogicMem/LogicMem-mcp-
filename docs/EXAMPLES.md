# Examples

All examples read your key from `LOGICMEM_API_KEY`. Get one at [logicmem.io/signup](https://logicmem.io/signup).

## Store, search and check

```python
import os
from logicmem import LogicMem, AuditChain

memory = LogicMem(api_key=os.environ["LOGICMEM_API_KEY"])

memory.log(
    text="Customer 4471 asked for a callback after 3 PM on weekdays.",
    category="preference",
    importance=7,
    tags=["support"],
    agent_id="support-bot",
)

for hit in memory.recall(query="when can we call customer 4471", limit=3):
    print(round(hit.get("score", 0), 2), hit["text"])

print(AuditChain(memory).verify()["chain_valid"])
```

## Hand off between a voice agent and a follow-up agent

```python
import os
from logicmem import A2AClient

key = os.environ["LOGICMEM_API_KEY"]

voice = A2AClient(api_key=key, agent_id="voice-intake")
voice.share(
    text="Caller wants a quote for 40 units by Thursday. Prefers email.",
    category="task",
    importance=8,
    tags=["quote"],
)

followup = A2AClient(api_key=key, agent_id="quote-writer")
for note in followup.sync():
    print("From", note["agent_id"], ":", note["text"])
```

## Keep a receipt and check an export offline

```python
import json, os
from logicmem import LogicMem, AuditChain

audit = AuditChain(LogicMem(api_key=os.environ["LOGICMEM_API_KEY"]))

# Today: save a receipt somewhere that isn't LogicMem.
with open("receipt.json", "w") as f:
    json.dump(audit.receipt(), f)

# Later: export (one page here; follow next_offset for big chains).
with open("export.json", "w") as f:
    json.dump(audit.export(), f)
```

Then, on any machine:

```bash
python3 verify/logicmem_verify.py export.json --receipt receipt.json
```

`VALID ...` means every entry your receipt covered is still there, unchanged. See [verify/README.md](../verify/README.md) for what it can and can't catch.

## Handle errors

```python
import os
from logicmem import LogicMem, AuthenticationError, PermissionDeniedError, RateLimitError

memory = LogicMem(api_key=os.environ["LOGICMEM_API_KEY"])
try:
    memory.log(text="Test note")
    print("Stored.")
except AuthenticationError:
    print("Check your key, or create a new one on your dashboard.")
except PermissionDeniedError as e:
    print("The server refused this for your key:", e)
except RateLimitError:
    print("Slow down and retry.")
```

## Call any hosted tool from Python

The SDK covers the REST calls above. For the other hosted tools (`logicframe_action_log`, `logicframe_memory_supersede` and so on), use an MCP client, or the curl steps in [MCP-PROTOCOL.md](MCP-PROTOCOL.md).
