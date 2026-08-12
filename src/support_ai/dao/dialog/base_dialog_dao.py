from abc import ABC, abstractmethod
from support_ai.dao.dialog.structs import Dialog, DialogMessage

class BaseDialogDAO(ABC):

    @abstractmethod
    def get_last_messages(self, dialog_id : int, count : int | None = None) -> list[DialogMessage]:
        """
        Забирает некоторое количество последних сообщений в диалоге.
        Если count = None, то возвращаются все сообщения.
        Сообщения возвращаются в порядке получения.
        """
        pass

    @abstractmethod
    def create_dialog(self) -> Dialog:
        """
        Создаёт новый диалог.
        """
        pass

    @abstractmethod
    def get_dialog_count(self) -> int:
        """
        Возвращает количество диалогов.
        """
        pass

    @abstractmethod
    def get_dialog(self, dialog_id : int) -> Dialog:
        """
        Возвращает запись для диалога.
        """
        pass

    @abstractmethod
    def delete_dialog(self, dialog_id : int):
        """
        Полностью удаляет диалог.
        """
        pass

    @abstractmethod
    def update_dialog(self, dialog : Dialog):
        """
        Обновляет содержимое диалога.
        """
        pass