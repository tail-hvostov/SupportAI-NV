import numpy as np
from pydantic.dataclasses import dataclass
from support_ai.dao.history_block.base_history_block_dao import BaseHistoryBlockDAO
from support_ai.dao.history_block.structs import HistoryBlock, HistoryBlockPair
from support_ai.llm.encoders.base_encoder import BaseEncoder

@dataclass
class HistorySelectorConfig:
    threshold : float = 0.5

class HistorySelector:
    config : HistorySelectorConfig
    encoder : BaseEncoder
    block_dao : BaseHistoryBlockDAO

    def __init__(self, encoder : BaseEncoder, block_dao : BaseHistoryBlockDAO, config : HistorySelectorConfig):
        """
        Класс, отвечающий за выбор релевантных подзапросу блоков истории.
        """
        self.config = config
        self.encoder = encoder
        self.block_dao = block_dao

    @staticmethod
    def __format_history_quan(pair : HistoryBlockPair) -> str:
        return f"Запрос: {pair.request}\nОтвет: {pair.response}"

    @staticmethod
    def __cosine_similarity(a : np.ndarray, b : np.ndarray) -> float:
        return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))

    def __calc_similarity(self, request_embedding : np.ndarray, history_block : HistoryBlock) -> float:
        formatted_pairs = [HistorySelector.__format_history_quan(i) for i in history_block.pairs]
        embeddings = self.encoder.encode_passage(formatted_pairs)

        avg = embeddings.mean(axis=0)
        return HistorySelector.__cosine_similarity(avg, request_embedding)

    def select_block(self, dialog_id : int, request : str) -> HistoryBlock | None:
        request_embedding = self.encoder.encode_query(request)

        history_blocks = self.block_dao.get_history_blocks(dialog_id)
        scored_blocks = [(i, self.__calc_similarity(request_embedding, i)) for i in history_blocks]
        best_block = None
        for item in scored_blocks:
            if (item[1] > self.config.threshold) and ((best_block is None) or (item[1] > best_block[1])):
                best_block = item

        if best_block is not None:
            return best_block[0]
        return None