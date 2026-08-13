from copy import copy, deepcopy
from pydantic import Field
from pydantic.dataclasses import dataclass
from support_ai.dao.dao_exceptions import DAOConflictException, DAOObjectNotFoundException
from support_ai.dao.dialog.base_dialog_dao import BaseDialogDAO
from support_ai.dao.dialog.structs import (
    Dialog,
    DialogMessage,
    DialogMessageOrigins,
    DialogStates,
    DialogSubanswer,
    DialogSubanswerStates
)

@dataclass
class DialogContext:
    dialog : Dialog
    conversation : list[DialogMessage] = Field(default_factory=list)
    subanswers : list[DialogSubanswer] = Field(default_factory=list)

class MemDialogDAO(BaseDialogDAO):
    dialog_counter = 0
    msg_counter = 0
    subans_counter = 0
    dialogs : dict[int, DialogContext] = {}

    def get_last_messages(self, dialog_id : int, count : int | None = None) -> list[DialogMessage]:
        if dialog_id not in self.dialogs:
            raise DAOObjectNotFoundException(f"There is not a dialog with id={dialog_id}")

        context = self.dialogs[dialog_id]
        if count is not None:
            return context.conversation[-count:] if count > 0 else []
        else:
            return context.conversation

    def create_dialog(self) -> Dialog:
        self.dialog_counter += 1
        dialog = Dialog(self.dialog_counter, DialogStates.AWAIT_REQUESTS)
        self.dialogs[dialog.dialog_id] = DialogContext(dialog)
        return copy(dialog)

    def get_dialog_count(self) -> int:
        return len(self.dialogs)

    def get_dialog(self, dialog_id : int) -> Dialog:
        if dialog_id not in self.dialogs:
            raise DAOObjectNotFoundException(f"There is not a dialog with id={dialog_id}")

        context  = self.dialogs[dialog_id]
        return copy(context.dialog)

    def delete_dialog(self, dialog_id : int):
        if dialog_id not in self.dialogs:
            raise DAOObjectNotFoundException(f"There is not a dialog with id={dialog_id}")
        self.dialogs.pop(dialog_id)

    def continue_dialog(self, dialog_id : int, requests : list[str], quans : list[tuple[str, str]]) -> Dialog:
        if dialog_id not in self.dialogs:
            raise DAOObjectNotFoundException(f"There is not a dialog with id={dialog_id}")
        context  = self.dialogs[dialog_id]
        if context.dialog.state != DialogStates.AWAIT_REQUESTS:
            raise DAOConflictException("Dialog must wait for new requests.")
        
        context.dialog.state = DialogStates.SUBANSWER_REVIEW
        for request in requests:
            self.msg_counter += 1
            context.conversation.append(DialogMessage(self.msg_counter, dialog_id, request, DialogMessageOrigins.USER))
        subanswers = []
        for quan in quans:
            self.subans_counter += 1
            subanswers.append(DialogSubanswer(self.subans_counter, dialog_id, quan[0], quan[1], DialogSubanswerStates.NOT_EVALUATED))
        context.subanswers = subanswers
        
        return copy(context.dialog)

    def get_subanswers(self, dialog_id : int, exclude_evaluated : bool = False) -> list[DialogSubanswer]:
        if dialog_id not in self.dialogs:
            raise DAOObjectNotFoundException(f"There is not a dialog with id={dialog_id}")
        context  = self.dialogs[dialog_id]

        if exclude_evaluated:
            return [copy(i) for i in context.subanswers if i.state == DialogSubanswerStates.NOT_EVALUATED]
        else:
            return deepcopy(context.subanswers)