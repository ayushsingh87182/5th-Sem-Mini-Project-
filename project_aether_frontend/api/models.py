"""Small typed result wrapper. API payloads remain dictionaries for contract flexibility."""
from dataclasses import dataclass
from typing import Any, Optional

@dataclass
class Result:
    ok: bool
    data: Any = None
    error: Optional[str] = None

    @classmethod
    def success(cls, data: Any) -> "Result":
        return cls(ok=True, data=data)

    @classmethod
    def failure(cls, message: str) -> "Result":
        return cls(ok=False, data=None, error=message)
