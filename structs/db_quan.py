from structs.quan import Quan
from dataclasses import dataclass

@dataclass
class DbQuan:
    id : str
    quan : Quan
    score : float