from abc import ABC, abstractmethod
from support_ai.dao.dialog.structs import DialogMessage

class BaseDialogDAO(ABC):

    @abstractmethod
    def get_messages(count : int) -> list[DialogMessage]:
        """
        Забирает некоторое количество последних сообщений в диалоге.
        """
        pass