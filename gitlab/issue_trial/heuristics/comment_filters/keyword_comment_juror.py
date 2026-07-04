from .base_comment_juror import BaseCommentJuror
from ...constants import *
import re

BANNED_PHRASES = [
    r"([^a-zA-Z(]|^)@[a-zA-Z]{1,3}\.[a-zA-Z]+",
    r"gitlabsrv\.bsuir",
    r"changed the incident status to",
    r"helpdesk\.bsuir\.by",
    r"assigned to this incident as related to",
    r"%7B%22reply%22%3A%22assigned%20to"
]
BANNED_PATTERNS = [re.compile(i) for i in BANNED_PHRASES]
BANNED_PATTERNS.append(re.compile(r'^https?://\S+$', re.IGNORECASE))

BANNED_ANSWER_PHRASES = [
    r"org\.springframework",
    r"org\.hibernate",
    r"SQL",
    r"class",
    r"java\.lang",
    r"change_log"
]
BANNED_ANSWER_PATTERNS = [re.compile(i) for i in BANNED_ANSWER_PHRASES]
BANNED_ANSWER_PATTERNS.append(re.compile(r'\b(SELECT|UPDATE|DELETE)\b.*?\b(FROM|WHERE|SET)\b', re.IGNORECASE | re.DOTALL))
BANNED_ANSWER_PATTERNS.append(re.compile(r'дебажить', re.IGNORECASE))

class KeywordCommentJuror(BaseCommentJuror):

    def __init__(self, _):
        """
        Этот фильтр пытается отсеять сообщения вида:
        Ivan Ivanov (@i.ivanov) пишет 08.06.2026 16:52:\n\n> Добрый день.\n>\n> Положите деньги под подушку и хлопните 2 раза в ладоши.\n"
        Такие сообщения отправляются support-bot и являются дубликатами реальных ответов сотрудников.
        Отличаются наличием в начале и конце фраз про то, кто пишет (с тегом), и про уважение от ЦИИРа.

        UPD:
        Другой понос теперь тоже отсеивается:
        "https://gitlabsrv.bsuir.by/oit/students-backend/-/issues/6145"
        """
        pass

    def evaluate_message(self, message) -> bool:
        for pattern in BANNED_PATTERNS:
            if pattern.search(message[COMMENT_BODY]):
                return False
        if message[COMMENT_AUTHOR] != AUTO_AUTHOR:
            for pattern in BANNED_ANSWER_PATTERNS:
                if pattern.search(message[COMMENT_BODY]):
                    return False
        return True