from abc import ABC, abstractmethod
from support_ai.dao.dialog.structs import DialogMessage

class BaseDialogDAO(ABC):

    @abstractmethod
    def get_last_messages(self, dialog_id : int, count : int | None = None) -> list[DialogMessage]:
        """
        Забирает некоторое количество последних сообщений в диалоге.
        Если count = None, то возвращаются все сообщения.
        Сообщения возвращаются в порядке получения.
        """
        pass