"""
LogicMem: prove what your AI agents did
=======================================

Python SDK for LogicMem. Every write your agents make through LogicMem
lands on a hash-chained, tamper-evident record for your workspace, and
your agents can share notes with each other in real time.

    import os
    from logicmem import LogicMem

    memory = LogicMem(api_key=os.environ["LOGICMEM_API_KEY"])
    memory.log("Deploy freeze starts Friday.", category="task", importance=8)
    print(memory.recall("deploy freeze"))
    print(memory.verify_audit_chain())

Get a key: create a free account at https://logicmem.io/signup and copy
the key from your dashboard, or request a pilot at
https://logicmem.io/design-partner/.
"""

from logicmem.a2a import A2AClient
from logicmem.audit import AuditChain
from logicmem.client import LogicMem
from logicmem.exceptions import (
    AuthenticationError,
    LogicMemError,
    MemoryNotFoundError,
    NetworkError,
    PermissionDeniedError,
    RateLimitError,
    ServerError,
    ValidationError,
)

__version__ = "0.2.0"

__all__ = [
    "LogicMem",
    "A2AClient",
    "AuditChain",
    "LogicMemError",
    "AuthenticationError",
    "PermissionDeniedError",
    "MemoryNotFoundError",
    "RateLimitError",
    "ServerError",
    "ValidationError",
    "NetworkError",
    "__version__",
]
