from dataclasses import field
from pydantic.dataclasses import dataclass

@dataclass
class HistoryBlockPair:
    request : str
    response : str
    block_id : int

@dataclass
class HistoryBlock:
    block_id : int
    pairs : list[HistoryBlockPair] = field(default_factory=list)