from abc import ABC, abstractmethod
import numpy as np
from support_ai.dao.quan.structs import Quan, SignedQuan

class BaseQuanDAO(ABC):

    @abstractmethod
    def add_data(self, vectors: np.ndarray, quans: list[Quan]):
        """
        Метод добавления вопросов-ответов в БД.
        Не выбрасывает исключения.
        """
        pass

    @abstractmethod
    def search_data(self, query_vector: np.ndarray, limit: int, threshold: float, min_rating: float | None = None) -> list[SignedQuan]:
        """
        Метод поиска похожих вопросов в Qdrant (в пространстве на основе косинусного сходства).
        query_vector - вектор вопроса.
        limit - топ вопросов по поиску (ближе всего лежат к задаваемому вопросу).
        threshold - порог, по которому идет поиск, выше определенного значения.

        Возвращает список вопросов ответов с указанной степенью схожести.
        Не выбрасывает исключения.
        """
        pass

    @abstractmethod
    def wipe(self):
        """
        Метод очистки векторной базы данных (Qdrant).
        Не выбрасывает исключения.
        """
        pass

    @abstractmethod
    def update_answer(self, point_id: str, quan : Quan):
        """
        Обновляет вопрос-ответ в базе данных.
        point_id - id вопрос-ответа.
        old_question - старый вопрос.
        new_answer - новый ответ на старый вопрос.

        Не выбрасывает исключения.
        """
        pass

    @abstractmethod
    def search_by_question(self, question : str) -> SignedQuan | None:
        """
        Выполняет поиск вектора по полю question.
        Ищет полное соответствие.
        Не выбрасывает исключения.
        """
        pass

    @abstractmethod
    def search_by_ids(self, ids : list[str]) -> list[SignedQuan]:
        """
        Метод ищет вопросы-ответы по id.
        Не выбрасывает исключения.
        """
        pass

    @abstractmethod
    def remove_by_ids(self, ids : list[str]):
        """
        Метод удаляет вопросы-ответы по id.
        Не выбрасывает исключения.
        """
        pass