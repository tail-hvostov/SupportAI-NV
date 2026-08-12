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

class DialogStates(str, Enum):
    AWAIT_REQUESTS = "AWAIT_REQUESTS"
    SUBANSWER_REVIEW = "SUBANSWER_REVIEW"
    FINAL_REVIEW = "FINAL_REVIEW"

@dataclass
class Dialog:
    dialog_id : int
    state : DialogStates