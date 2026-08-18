from enum import Enum
from pydantic.dataclasses import dataclass

class DialogMessageOrigins(str, Enum):
    SUPPORT = "SUPPORT"
    USER = "USER"

@dataclass
class DialogMessage:
    msg_id : int
    dialog_id : int
    content : str
    origin : DialogMessageOrigins

class DialogStates(int, Enum):
    AWAIT_REQUESTS = 0
    SUBANSWER_REVIEW = 1
    FINAL_REVIEW = 2

@dataclass
class Dialog:
    dialog_id : int
    state : DialogStates

class DialogSubanswerStates(int, Enum):
    NOT_EVALUATED = 0
    APPROVED = 1
    REPLACED = 2
    CONFIRMED = 3
    REJECTED = 4

@dataclass
class DialogSubanswer:
    subans_id : int
    dialog_id : int
    question : str
    answer : str
    state : DialogSubanswerStates
