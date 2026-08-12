from support_ai.dao.dao_exceptions import DAOObjectNotFoundException
from support_ai.dao.dialog.base_dialog_dao import BaseDialogDAO
from support_ai.dao.dialog.structs import Dialog, DialogMessage, DialogStates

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
        dialog = Dialog(self.dialog_counter, DialogStates.AWAIT_REQUESTS)
        self.dialogs[dialog.dialog_id] = (dialog, [])
        return dialog

    def get_dialog_count(self) -> int:
        return len(self.dialogs)

    def get_dialog(self, dialog_id : int) -> Dialog:
        if dialog_id not in self.dialogs:
            raise DAOObjectNotFoundException(f"There is not a dialog with id={dialog_id}")

        dialog, _  = self.dialogs[dialog_id]
        return dialog

    def delete_dialog(self, dialog_id : int):
        if dialog_id not in self.dialogs:
            raise DAOObjectNotFoundException(f"There is not a dialog with id={dialog_id}")
        self.dialogs.pop(dialog_id)

    def update_dialog(self, dialog : Dialog):
        if dialog.dialog_id not in self.dialogs:
            raise DAOObjectNotFoundException(f"There is not a dialog with id={dialog.dialog_id}")
        
        _, conversation  = self.dialogs[dialog.dialog_id]
        self.dialogs[dialog.dialog_id] = (dialog, conversation)