from .base_comment_juror import BaseCommentJuror
from ...constants import *

class ConfCommentJuror(BaseCommentJuror):

    def __init__(self, original_record):
        """
        Просто тупо отсеивает всё, где confidential = true.
        Это также отсеивает некоторые реальные ответы, но мб качество так будет получше...
        """
        pass

    def evaluate_message(self, message) -> bool:
        confidential = message.get(COMMENT_CONFIDENTIAL)
        return confidential == False