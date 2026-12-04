# Agent-to-agent sharing

The problem: your agents can't see each other's work, so you carry it between them by hand. With LogicMem, one agent shares a note and your other agents on the same workspace pick it up. Each share goes on the same hash-chained audit record as every other write, with the sending agent's ID, so you can later show who told whom what, and when.

This is LogicMem's own sharing over MCP and REST. It is not an implementation of the Agent2Agent (A2A) open protocol.

## Setup

- Give every agent a key for the same workspace.
- Give every agent a stable `agent_id` ("researcher", "support-bot"). Use the same one every time.

## Over MCP

Share:

```json
{"name": "logicframe_memory_share",
 "arguments": {"to_agent": "all", "from_agent": "researcher",
               "text": "Q3 report is due Friday. Cost breakdown first."}}
```

`to_agent` can be one agent's ID or `all`.

Catch up (see the quirk note in [MCP-PROTOCOL.md](MCP-PROTOCOL.md#known-quirk)):

```json
{"name": "logicframe_memory_sync_check",
 "arguments": {"client_id": "", "agent_id": "executor"}}
```

Pass the newest timestamp you saw as `since_timestamp` next time.

## In Python

```python
import os
from logicmem import A2AClient

key = os.environ["LOGICMEM_API_KEY"]

researcher = A2AClient(api_key=key, agent_id="researcher")
researcher.share(text="Q3 report is due Friday. Cost breakdown first.", category="task", importance=9)

executor = A2AClient(api_key=key, agent_id="executor")
for note in executor.sync():
    print(note["agent_id"], "shared:", note["text"], "at", note["created_at"])

# Keep the server's sync_timestamp and pass it as `since` next time.
last = executor.sync_raw()["sync_timestamp"]
newer = executor.sync(since=last)
```

`sync()` leaves out shares the calling agent wrote.

## How delivery works

- **Live.** Agents connected to the hosted MCP server that keep the MCP GET event stream open get a `new_shared_memory` notification when a share is made (it arrived in under half a second in our Dec 4, 2026 test). Delivery isn't guaranteed, so pair it with catch-up.
- **Catch-up.** Any agent can fetch recent shares with `sync()` or `logicframe_memory_sync_check`. It returns a limited recent batch, so a short answer is not proof that every share came back.
- **Acting on it.** A notification tells the agent a share exists. Whether the agent then runs a task depends on its own platform.

## What goes on the record

The share's text, the sending agent, the time and the entry ID go on your workspace's hash-chained record. Not whole conversations, and not the actions agents take afterward unless they record them with `logicframe_action_log`.
