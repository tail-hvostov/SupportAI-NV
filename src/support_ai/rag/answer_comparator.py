from support_ai.dao.quan.structs import Quan
from support_ai.llm.encoders.base_encoder import BaseEncoder
import numpy as np
from numpy.linalg import norm
from pydantic.dataclasses import dataclass

@dataclass
class AnswerComparatorConfig:
    error_value : float

class AnswerComparator:
    """
    Компонент, предназначенный для оценки схожести автоматических ответов системы с представленными ранее примерами.
    Я сильно не заморачивался пока и просто прогоняю ответы через энкодер.
    """
    
    encoder : BaseEncoder
    config : AnswerComparatorConfig

    def __init__(self, encoder : BaseEncoder, config : AnswerComparatorConfig):
        self.encoder = encoder
        self.config = config

    @staticmethod
    def __cosine_similarity(vec1 : np.ndarray, vec2 : np.ndarray) -> float:
        return np.dot(vec1, vec2) / (norm(vec1) * norm(vec2))

    def compare(self, answer : str, examples : list[Quan]) -> list[float]:
        """
        Метод, оценивающий соответствие примеров сгенерированному ответу.
        Возвращает список оценок сходства.
        """
        final_vec = self.encoder.encode_passage(answer)
        example_vecs = [self.encoder.encode_passage(i.answer) for i in examples]

        scores = [(AnswerComparator.__cosine_similarity(final_vec, vec) - self.config.error_value) for vec in example_vecs]
        scores = [i if i > 0.0 else 0.0 for i in scores]
        max_score = 1.0 - self.config.error_value
        scores = [float(i / max_score) for i in scores]
        return scores