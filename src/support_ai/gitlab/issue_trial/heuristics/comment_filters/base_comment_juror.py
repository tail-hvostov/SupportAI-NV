from abc import ABC, abstractmethod

class BaseCommentJuror(ABC):
    """Интерфейс для объектов, отсеивающих автоматические сообщения."""

    @abstractmethod
    def __init__(self, original_record):
        """Я решил обязать всех "присяжных" ознакамливаться с исходным вопросом."""
        pass

    @abstractmethod
    def evaluate_message(self, message) -> bool:
        """
        Метод принимает исходное сообщение и с помощью эвристик решает,
        написано ли сообщение ботом.

        Возвращает False, если сообщение написано ботом.
        """
        pass