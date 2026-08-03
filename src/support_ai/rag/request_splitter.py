from pydantic.dataclasses import dataclass
from support_ai.dao.dialog.base_dialog_dao import BaseDialogDAO
from support_ai.dao.dialog.structs import DialogMessageOrigin
from support_ai.llm.generators.base_generator import BaseGenerator

@dataclass
class RequestSplitterConfig:
    system_prompt : str
    prev_count : int

class RequestSplitter:
    generator : BaseGenerator
    config : RequestSplitterConfig
    dialog_dao : BaseDialogDAO

    def __init__(self, generator : BaseGenerator, dialog_dao : BaseDialogDAO, config : RequestSplitterConfig):
        """
        Класс, отвечающий за расчленение запросов и отбрасывание ненужных частей.
        """
        self.generator = generator
        self.config = config
        self.dialog_dao = dialog_dao

    def __make_context(self, dialog_id : int, request : str) -> str:
        result = ""
        messages = self.dialog_dao.get_messages(dialog_id, self.config.prev_count)
        if messages:
            result += "ПРЕДЫДУЩАЯ ИСТОРИЯ:\n"
            for message in messages:
                if message.origin == DialogMessageOrigin.USER:
                    msg_line = "П: "
                else:
                    msg_line = "Р: "
                msg_line += message.content.strip() + "\n"
                result += msg_line
            result += "\n"
        result += "СКЛЕЙКА:\n"
        result += request.strip()
        result += "\n\nПОДЗАПРОСЫ:\n"
        return result

    def split_request(self, dialog_id : int, request : str) -> list[str]:
        request = request.strip()
        if not request:
            return []
        context = self.__make_context(dialog_id, request)
        return []