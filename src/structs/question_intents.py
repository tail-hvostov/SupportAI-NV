from enum import Enum

class QuestionIntents(str, Enum):
    SEARCH = "SEARCH"
    REGENERATE = "REGENERATE"
    FOLLOWUP = "FOLLOWUP"