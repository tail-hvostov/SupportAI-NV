from dataclasses import field
from pydantic.dataclasses import dataclass

@dataclass
class HistoryBlockPair:
    request : str
    response : str

@dataclass
class HistoryBlock:
    pairs : list[HistoryBlockPair] = field(default_factory=list)