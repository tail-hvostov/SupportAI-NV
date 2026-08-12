from support_ai.dao.dao_exceptions import DAOObjectNotFoundException
from support_ai.dao.dialog.base_dialog_dao import BaseDialogDAO
from support_ai.dao.dialog.structs import Dialog, DialogMessage

class MemDialogDAO(BaseDialogDAO):
    dialogs : list[list[DialogMessage]] = []

    def get_last_messages(self, dialog_id : int, count : int | None = None) -> list[DialogMessage]:
        if (dialog_id < 0) or (dialog_id >= len(self.dialogs)):
            raise DAOObjectNotFoundException(f"There is not a dialog with id={dialog_id}")

        dialog = self.dialogs[dialog_id]
        return dialog[-count:] if count > 0 else []

    def create_dialog(self) -> Dialog:
        self.dialogs.append([])
        return Dialog(len(self.dialogs) - 1)

    def get_dialog_count(self) -> int:
        return len(self.dialogs)