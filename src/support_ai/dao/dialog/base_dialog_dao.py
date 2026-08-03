from abc import ABC, abstractmethod
from support_ai.dao.dialog.structs import DialogMessage

class BaseDialogDAO(ABC):

    @abstractmethod
    def get_messages(self, dialog_id : int, count : int) -> list[DialogMessage]:
        """
        Забирает некоторое количество последних сообщений в диалоге.
        """
        pass