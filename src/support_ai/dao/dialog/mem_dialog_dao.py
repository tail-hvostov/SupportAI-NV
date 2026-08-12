from support_ai.dao.dao_exceptions import DAOObjectNotFoundException
from support_ai.dao.dialog.base_dialog_dao import BaseDialogDAO
from support_ai.dao.dialog.structs import Dialog, DialogMessage

class MemDialogDAO(BaseDialogDAO):
    dialog_counter = 0
    dialogs : dict[int, (Dialog, list[DialogMessage])] = {}

    def get_last_messages(self, dialog_id : int, count : int | None = None) -> list[DialogMessage]:
        if dialog_id not in self.dialogs:
            raise DAOObjectNotFoundException(f"There is not a dialog with id={dialog_id}")

        _, conversation = self.dialogs[dialog_id]
        if count is not None:
            return conversation[-count:] if count > 0 else []
        else:
            return conversation

    def create_dialog(self) -> Dialog:
        self.dialog_counter += 1
        dialog = Dialog(self.dialog_counter)
        self.dialogs[dialog.dialog_id] = (dialog, [])
        return dialog

    def get_dialog_count(self) -> int:
        return len(self.dialogs)