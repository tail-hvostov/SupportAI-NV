from datetime import date
from dataclasses import dataclass

@dataclass
class Quan:
    question : str
    answer : str
    rating : float
    rating_updated : date