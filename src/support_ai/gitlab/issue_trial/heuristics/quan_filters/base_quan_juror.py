from abc import ABC, abstractmethod

class BaseQuanJuror(ABC):
    
    @abstractmethod
    def evaluate_quan(self, message) -> bool:
        """
        Метод принимает вопрос-ответ и с помощью эвристик решает,
        допустимо ли его наличие в БД.

        Возвращает False, если вопрос-ответ признан недопустимым.
        """
        pass