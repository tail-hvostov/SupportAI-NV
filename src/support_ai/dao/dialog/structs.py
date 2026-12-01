from enum import Enum
from pydantic.dataclasses import dataclass

class DialogMessageOrigins(int, Enum):
    SUPPORT = 0
    USER = 1

@dataclass
class DialogMessage:
    msg_id : int
    dialog_id : int
    content : str
    origin : DialogMessageOrigins

class DialogStates(int, Enum):
    AWAIT_REQUESTS = 0
    REVIEW = 1

@dataclass
class Dialog:
    dialog_id : int
    state : DialogStates
    msg_stack : int

@dataclass
class DialogSubanswer:
    subans_id : int
    dialog_id : int
    question : str
    answer : str
    quan_ids : list[str]