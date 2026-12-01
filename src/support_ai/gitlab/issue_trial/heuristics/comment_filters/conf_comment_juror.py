from .base_comment_juror import BaseCommentJuror
from ...constants import *

class ConfCommentJuror(BaseCommentJuror):
    """
    Просто тупо отсеивает всё, где confidential = true.
    Это также отсеивает некоторые реальные ответы, но мб качество так будет получше...
    """

    def __init__(self, original_record):
        pass

    def evaluate_message(self, message) -> bool:
        confidential = message.get(COMMENT_CONFIDENTIAL)
        return confidential == False