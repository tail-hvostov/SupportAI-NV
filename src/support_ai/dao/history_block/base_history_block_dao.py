from abc import ABC, abstractmethod
from support_ai.dao.history_block.structs import HistoryBlock

class BaseHistoryBlockDAO(ABC):

    @abstractmethod
    def get_history_blocks(self, dialog_id : int) -> list[HistoryBlock]:
        """
        Метод для получения блоков истории диалога по его id.
        """
        pass