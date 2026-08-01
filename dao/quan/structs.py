from pydantic.dataclasses import dataclass
from datetime import date

@dataclass
class Quan:
    question : str
    answer : str
    rating : float
    rating_updated : date

@dataclass
class SignedQuan:
    id : str
    quan : Quan
    score : float