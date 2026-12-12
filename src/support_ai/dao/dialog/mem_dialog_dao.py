from copy import copy, deepcopy
from pydantic import Field
from pydantic.dataclasses import dataclass
from support_ai.dao.dao_exceptions import DAOObjectNotFoundException
from support_ai.dao.dialog.base_dialog_dao import BaseDialogDAO
from support_ai.dao.dialog.structs import (
    Dialog,
    DialogMessage,
    DialogSubanswer
)

@dataclass
class DialogContext:
    dialog : Dialog
    conversation : list[DialogMessage] = Field(default_factory=list)
    subanswers : list[DialogSubanswer] = Field(default_factory=list)

class MemDialogDAO(BaseDialogDAO):
    dialog_counter : int
    msg_counter : int
    subans_counter : int
    dialogs : dict[int, DialogContext]
    subans_map : dict[int, DialogSubanswer]

    def __init__(self):
        self.dialog_counter = 0
        self.msg_counter = 0
        self.subans_counter = 0
        self.dialogs = {}
        self.subans_map = {}

    def get_last_messages(self, dialog_id : int, count : int | None = None) -> list[DialogMessage]:
        if dialog_id not in self.dialogs:
            return []

        context = self.dialogs[dialog_id]
        if count is not None:
            return context.conversation[-count:] if count > 0 else []
        else:
            return context.conversation

    def create_dialog(self, dialog : Dialog) -> Dialog:
        self.dialog_counter += 1
        val = copy(dialog)
        val.dialog_id = self.dialog_counter
        self.dialogs[val.dialog_id] = DialogContext(val)
        return copy(val)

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

        context  = self.dialogs[dialog_id]
        for subans in context.subanswers:
            self.subans_map.pop(subans.subans_id)
        self.dialogs.pop(dialog_id)

    def get_subanswers(self, dialog_id : int) -> list[DialogSubanswer]:
        if dialog_id not in self.dialogs:
            raise DAOObjectNotFoundException(f"There is not a dialog with id={dialog_id}")
        context  = self.dialogs[dialog_id]
        return deepcopy(context.subanswers)

    def update_dialog(self, dialog : Dialog):
        if dialog.dialog_id not in self.dialogs:
            raise DAOObjectNotFoundException(f"There is not a dialog with id={dialog.dialog_id}")
        context  = self.dialogs[dialog.dialog_id]
        context.dialog = copy(dialog)

    def add_messages(self, dialog_id : int, messages : list[DialogMessage]):
        if dialog_id not in self.dialogs:
            raise DAOObjectNotFoundException(f"There is not a dialog with id={dialog_id}")
        context  = self.dialogs[dialog_id]

        extension = deepcopy(messages)
        for msg in extension:
            self.msg_counter += 1
            msg.msg_id = self.msg_counter
        context.conversation.extend(extension)

    def pop_messages(self, dialog_id : int, count : int):
        if dialog_id not in self.dialogs:
            raise DAOObjectNotFoundException(f"There is not a dialog with id={dialog_id}")
        context  = self.dialogs[dialog_id]
        conversation = context.conversation
        context.conversation = conversation[count:] if count >= len(conversation) else conversation[:-count]

    def set_subanswers(self, dialog_id : int, subanswers : list[DialogSubanswer]):
        if dialog_id not in self.dialogs:
            raise DAOObjectNotFoundException(f"There is not a dialog with id={dialog_id}")
        context  = self.dialogs[dialog_id]

        for subans in context.subanswers:
            self.subans_map.pop(subans.subans_id)

        ans = deepcopy(subanswers)
        for a in ans:
            self.subans_counter += 1
            a.subans_id = self.subans_counter
            self.subans_map[a.subans_id] = a
        context.subanswers = ans

    def get_subanswer(self, subans_id : int) -> DialogSubanswer:
        if subans_id not in self.subans_map:
            raise DAOObjectNotFoundException(f"There is not a subanswer with id={subans_id}")
        return deepcopy(self.subans_map[subans_id])

    def update_subanswer(self, subans : DialogSubanswer):
        if subans.subans_id not in self.subans_map:
            raise DAOObjectNotFoundException(f"There is not a subanswer with id={subans.subans_id}")
        ins = deepcopy(subans)

        context  = self.dialogs[subans.dialog_id]
        old = self.subans_map[subans.subans_id]

        context.subanswers[context.subanswers.index(old)] = ins
        self.subans_map[subans.subans_id] = ins

    def get_dialogs(self) -> list[Dialog]:
        result = []
        for ctx in self.dialogs.values():
            result.append(copy(ctx.dialog))
        return result