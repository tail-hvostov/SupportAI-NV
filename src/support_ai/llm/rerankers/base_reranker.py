from abc import ABC, abstractmethod
from typing import Iterable
from pydantic import BaseModel

class BaseRerankerConfig(BaseModel):
    model_path : str

class BaseReranker(ABC):

    @abstractmethod
    def rerank_documents(self, question : str, documents : list[str], prompt : str | None = None) -> Iterable[float]:
        """
        Метод принимает набор документов после энкодера и переранжирует их.

        Возвращает список, содержащий score для каждого документа.
        """
        pass