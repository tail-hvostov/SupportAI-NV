from .base_quan_juror import BaseQuanJuror
from ...constants import *
import re

ALLOWED_REGEXPR = r'a-zA-Zа-яА-ЯёЁ0-9\s.,!?;:\'\"()-'
INVALID_PATTERN = re.compile(rf'[^{ALLOWED_REGEXPR}]')

class AntiVietnamQuanJuror(BaseQuanJuror):
    """
    Причина существования этого фильтра довольно прозаична. Система
    "Анти-Владислав" не отфильтровывает вьетнамские артефакты
    электронной почты, потому что таких случаев относительно мало,
    а возни с вьетнамскими артефактами много. Этот фильтр будет
    уничтожать всё, что содержит что-либо, кроме английских и русских
    букв, цифр и спецсимволов, если при этом вопрос-ответ содержит
    символ @. 
    """

    @staticmethod
    def __is_text_local(text : str) -> bool:
        if INVALID_PATTERN.search(text):
            return False
        return True

    def evaluate_quan(self, message) -> bool:
        result = True
        if '@' in message[QUAN_ANSWER]:
            result = AntiVietnamQuanJuror.__is_text_local(message[QUAN_ANSWER])
        if result and ('@' in message[QUAN_QUESTION]):
            result = AntiVietnamQuanJuror.__is_text_local(message[QUAN_QUESTION])
        return result