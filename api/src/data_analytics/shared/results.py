from typing import Any

from pydantic import BaseModel, Field

from .honesty import Trust


class Result(BaseModel):
    method: str
    summary: str = ""
    values: dict[str, Any] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)
    trust: Trust | None = None
    artifact: Any = None

    model_config = {"arbitrary_types_allowed": True}

    def __repr__(self) -> str:
        return f"<Result method={self.method!r} summary={self.summary!r}>"
