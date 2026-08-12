from enum import Enum
from pydantic.dataclasses import dataclass

class DialogMessageOrigin(str, Enum):
    SUPPORT = "SUPPORT"
    USER = "USER"

@dataclass
class DialogMessage:
    msg_id : int
    dialog_id : int
    content : str
    origin : DialogMessageOrigin

@dataclass
class Dialog:
    dialog_id : int