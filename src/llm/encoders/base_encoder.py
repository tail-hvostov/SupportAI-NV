from abc import ABC, abstractmethod
from pydantic import BaseModel
import numpy as np

class BaseEncoderConfig(BaseModel):
    model_path : str

class BaseEncoder(ABC):

    @abstractmethod
    def encode_query(self, inp : str | list[str]) -> np.ndarray:
        """
        Метод для кодирования вопроса пользователя.
        Может принимать как один, так и список вопросов.
        В определённых моделях сохранённые вопросы
        и вопросы пользователя желательно кодировать по-разному.
        """
        pass

    @abstractmethod
    def encode_passage(self, inp : str | list[str]) -> np.ndarray:
        """
        Метод для кодирования сохранённых вопросов.
        Может принимать как один, так и список вопросов.
        В определённых моделях сохранённые вопросы
        и вопросы пользователя желательно кодировать по-разному.
        """
        pass

    @abstractmethod
    def get_embedding_size(self) -> int:
        """
        Возвращает длину порождаемых векторов.
        """
        pass