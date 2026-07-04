from .base_comment_juror import BaseCommentJuror
from datetime import datetime
from ...constants import *

class TimeCommentJuror(BaseCommentJuror):
    prev_time : datetime
    """
    Если интервал между сообщениями меньше заданного числа секунд,
    то второе сообщение отбрасывается
    """
    TIME_LIMIT : int = 5

    def __init__(self, original_record):
        """
        Ищет сообщения ботов, вычисляя разницу во времени отправки между сообщениями.
        """
        self.prev_time = datetime.fromisoformat(original_record[RECORD_CREATED_AT])

    def evaluate_message(self, message) -> bool:
        cur_time : datetime = datetime.fromisoformat(message[COMMENT_CREATED_AT])
        seconds = (cur_time - self.prev_time).total_seconds()
        result = (seconds >= self.TIME_LIMIT)

        self.prev_time = cur_time
        return result