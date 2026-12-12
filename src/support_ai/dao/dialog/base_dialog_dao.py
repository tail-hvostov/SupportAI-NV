from abc import ABC, abstractmethod
from support_ai.dao.dialog.structs import Dialog, DialogMessage, DialogSubanswer

class BaseDialogDAO(ABC):

    @abstractmethod
    def create_dialog(self, dialog : Dialog) -> Dialog:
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
        Обновляет запись для диалога.
        """
        pass

    @abstractmethod
    def get_last_messages(self, dialog_id : int, count : int | None = None) -> list[DialogMessage]:
        """
        Забирает некоторое количество последних сообщений в диалоге.
        Если count = None, то возвращаются все сообщения.
        Сообщения возвращаются в порядке получения.
        """
        pass

    @abstractmethod
    def add_messages(self, dialog_id : int, messages : list[DialogMessage]):
        """
        Добавляет в конец диалога новые сообщения.
        """
        pass

    @abstractmethod
    def pop_messages(self, dialog_id : int, count : int):
        """
        Удаляет несколько последних сообщений из диалога.
        """
        pass

    @abstractmethod
    def get_subanswers(self, dialog_id : int) -> list[DialogSubanswer]:
        """
        Возвращает промежуточные ответы диалога.
        """
        pass

    @abstractmethod
    def set_subanswers(self, dialog_id : int, subanswers : list[DialogSubanswer]):
        """
        Устанавливает список промежуточных ответов для диалога.
        """
        pass

    @abstractmethod
    def get_subanswer(self, subans_id : int) -> DialogSubanswer:
        """
        Находит промежуточный ответ по его id.
        """
        pass

    @abstractmethod
    def update_subanswer(self, subans : DialogSubanswer):
        """
        Обновляет указанный промежуточный ответ.
        """
        pass

    @abstractmethod
    def get_dialogs(self) -> list[Dialog]:
        """
        Возвращает список всех диалогов.
        """
        pass