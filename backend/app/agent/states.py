from pydantic import BaseModel, Field
from dataclasses import dataclass, field
from typing import Annotated, Literal, TypedDict, List, Optional
from langchain_core.messages import AnyMessage
from langgraph.graph import add_messages

class Router(TypedDict):
    """Classify user query."""
    logic: str
    type: Literal["general-query", "additional-query", "graphrag-query", "image-query", "file-query"]
    question: str

class GradeHallucinations(BaseModel):
    """Binary score for hallucination."""
    binary_score: str = Field(
        description="Answer is grounded in facts, '1' or '0'"
    )

@dataclass(kw_only=True)
class AgentState:
    """State of the 'Lingxi Zhishou' agent."""
    messages: Annotated[list[AnyMessage], add_messages] = field(default_factory=list)
    router: Router = field(default_factory=lambda: Router(type="general-query", logic="", question=""))
    context_docs: List[dict] = field(default_factory=list)
    answer: str = field(default_factory=str)
    hallucination_score: str = field(default_factory=lambda: "0")
    # To track which tools/nodes were used
    used_tools: List[str] = field(default_factory=list)
