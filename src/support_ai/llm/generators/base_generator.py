from abc import ABC, abstractmethod
from pydantic import BaseModel

class BaseGeneratorConfig(BaseModel):
    model_path : str

class BaseGenerator(ABC):

    @abstractmethod
    def generate_text(self, system_prompt : str, context : str, question : str, collection_key : int = 0, sampling_enabled : bool = True) -> str:
        """
        Метод для генерации текста.
        Если collection_key = 0, то будет применён стандартный набор стоп-слов.
        """
        pass

    @abstractmethod
    def add_stop_words_collection(self, stop_words : list[str]) -> int:
        """
        Метод для добавления набора стоп-слов.
        Возвращает ключ для доступа к набору.
        """
        pass