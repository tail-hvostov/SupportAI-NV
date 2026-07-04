from abc import ABC, abstractmethod
from pydantic import BaseModel

class BaseGeneratorConfig(BaseModel):
    model_path : str

class BaseGenerator(ABC):

    @abstractmethod
    def generate_text(self, system_prompt : str, context : str, question : str, collection_key : str = "") -> str:
        """
        Метод для генерации текста.
        """
        pass

    @abstractmethod
    def add_stop_words_collection(self, key : str, stop_words : list[str]):
        """
        Метод для добавления набора стоп-слов.
        """
        pass