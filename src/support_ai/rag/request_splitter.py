import json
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

    def __make_context(self, dialog_id : int) -> str:
        result = ""
        messages = self.dialog_dao.get_messages(dialog_id, self.config.prev_count)
        result += "ПРЕДЫДУЩИЕ СООБЩЕНИЯ:\n"
        for message in messages:
            if message.origin == DialogMessageOrigin.USER:
                msg_line = "П: "
            else:
                msg_line = "Р: "
            msg_line += message.content.strip() + "\n"
            result += msg_line
        result += "\n"
        return result

    def __make_question(self, request : str):
        result = "СКЛЕЙКА:\n" + request.strip() + "\n\nПОДЗАПРОСЫ:\n"
        return result

    def split_request(self, dialog_id : int, request : str) -> list[str]:
        request = request.strip()
        if not request:
            return []
        
        context = self.__make_context(dialog_id)
        question = self.__make_question(request)
        response = self.generator.generate_text(self.config.system_prompt, context, question)

        try:
            result = json.loads(response)
            if not isinstance(result, list):
                result = []
            else:
                result = [x for x in result if isinstance(x, str)]
        except json.JSONDecodeError:
            result = []

        return result