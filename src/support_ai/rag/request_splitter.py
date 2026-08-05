import json
from pydantic import TypeAdapter, ValidationError
from pydantic.dataclasses import dataclass
from support_ai.dao.dialog.base_dialog_dao import BaseDialogDAO
from support_ai.dao.dialog.structs import DialogMessageOrigin
from support_ai.llm.generators.base_generator import BaseGenerator

@dataclass
class RequestSplitterConfig:
    system_prompt : str
    prev_count : int

@dataclass
class RequestSplitSample:
    text : str
    clarify : bool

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

    @staticmethod
    def __clear_incoming_requests(incoming_requests : list[str]) -> list[str]:
        result = []
        for item in incoming_requests:
            val = item.strip()
            if val != "":
                result.append(val)
        return result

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

    def __make_question(self, incoming_requests : list[str]):
        result = "НОВЫЕ СООБЩЕНИЯ:\n"
        for i in range(len(incoming_requests)):
            result += f"{i + 1}. {incoming_requests[i].strip()}\n"
        result += "\nПОДЗАПРОСЫ:\n"
        return result

    @staticmethod
    def __extract_json_output(response : str) -> str:
        json_output = response
        index = response.rfind("ОБЪЯСНЕНИЯ:")
        if index != -1:
            json_output = json_output[:index]
        index = json_output.find("ПОДЗАПРОСЫ:")
        if index != -1:
            json_output = json_output[index + len("ПОДЗАПРОСЫ:"):]
        json_output = json_output.strip()
        return json_output

    def split_request(self, dialog_id : int, incoming_requests : list[str]) -> list[RequestSplitSample]:
        incoming_requests = RequestSplitter.__clear_incoming_requests(incoming_requests)
        if not incoming_requests:
            return []
        
        context = self.__make_context(dialog_id)
        question = self.__make_question(incoming_requests)
        response = self.generator.generate_text(self.config.system_prompt, context, question)
        json_output = RequestSplitter.__extract_json_output(response)

        sample_adapter = TypeAdapter(RequestSplitSample)
        try:
            results = json.loads(json_output)
            samples = []
            if isinstance(results, list):
                for item in results:
                    try:
                        sample = sample_adapter.validate_python(item)
                        samples.append(sample)
                    except ValidationError:
                        pass
        except json.JSONDecodeError:
            samples = []

        return samples