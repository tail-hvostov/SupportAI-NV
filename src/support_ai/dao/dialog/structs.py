from enum import Enum
from pydantic.dataclasses import dataclass

class DialogMessageOrigin(str, Enum):
    SUPPORT = "SUPPORT"
    USER = "USER"

@dataclass
class DialogMessage:
    content : str
    origin : DialogMessageOrigin