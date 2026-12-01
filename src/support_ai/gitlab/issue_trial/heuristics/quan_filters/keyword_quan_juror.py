from .base_quan_juror import BaseQuanJuror
from ...constants import *
import re
from ...string_utils import count_words

LETTER_PATTERN = re.compile(r"[^\W\d_]")

TYPICAL_PHRASES = [
    r"здравствуйте",
    r"добрый\s+день",
    r"пожалуйста",
    r"спасибо\s+большое",
    r"спасибо\s+огромное",
    r"спасибо",
    r"хорошего\s+дня"
]
TYPICAL_PATTERNS = [re.compile(i, flags=re.IGNORECASE) for i in TYPICAL_PHRASES]

TYPICAL_ANSWER_PHRASES = [
    r"Ошибка сети при обращении к боту\.",
    r"Исправили",
    r"Исправлено",
    r"Можете\s+проверять",
    r"С уважением, ОИТ ЦИИР",
    r"всё\s+сделали",
    r"все\s+сделали",
    r"все сделано",
    r"всё сделано",
    r"проверяйте",
    r"можете\s+проверять",
    r"проверьте"
]
TYPICAL_ANSWER_PATTERNS = [re.compile(i, flags=re.IGNORECASE) for i in TYPICAL_ANSWER_PHRASES]
MIN_WORD_COUNT = 3

class KeywordQuanJuror(BaseQuanJuror):
    """
    Предполагается, что это будет главный фильтр третьей линии.
    Он ищет наличие хоть каких-то букв в сообщения или вопросах.
    """

    @staticmethod
    def __remove_typical_words(text : str) -> str:
        if not text:
            return text
        for pattern in TYPICAL_PATTERNS:
            text = pattern.sub('', text)
        return text.strip()

    @staticmethod
    def __remove_typical_answer_words(text : str) -> str:
        if not text:
            return text
        text = KeywordQuanJuror.__remove_typical_words(text)
        for pattern in TYPICAL_ANSWER_PATTERNS:
            text = pattern.sub('', text)
        return text.strip()

    def evaluate_quan(self, message):
        question : str = message[QUAN_QUESTION]
        answer : str = message[QUAN_ANSWER]

        question = KeywordQuanJuror.__remove_typical_words(question)
        answer = KeywordQuanJuror.__remove_typical_answer_words(answer)

        if not (question and answer):
            return False

        if not (LETTER_PATTERN.search(question) and LETTER_PATTERN.search(answer)):
            return False
        
        if (count_words(question) < MIN_WORD_COUNT) or (count_words(answer) < MIN_WORD_COUNT):
            return False

        return True