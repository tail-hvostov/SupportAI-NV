from dataclasses import field
import json
from pydantic import TypeAdapter, ValidationError
from pydantic.dataclasses import dataclass
from support_ai.dao.dialog.base_dialog_dao import BaseDialogDAO
from support_ai.dao.dialog.structs import DialogMessageOrigins
from support_ai.llm.generators.base_generator import BaseGenerator
import re

@dataclass
class RequestSplitterConfig:
    system_prompt : str
    prev_count : int
    incoming_prefix : str
    history_prefix : str
    output_prefix : str
    stop_words : list[str] = field(default_factory=list)
    stop_words_enabled : bool = True

@dataclass
class RequestSplitSample:
    text : str
    clarify : bool

class RequestSplitter:
    generator : BaseGenerator
    config : RequestSplitterConfig
    dialog_dao : BaseDialogDAO
    json_output_pattern : re.Pattern
    stop_words_collection : int

    def __init__(self, generator : BaseGenerator, dialog_dao : BaseDialogDAO, config : RequestSplitterConfig):
        """
        Класс, отвечающий за расчленение запросов и отбрасывание ненужных частей.
        """
        self.generator = generator
        self.config = config
        self.dialog_dao = dialog_dao

        RECORD_REGEXPR = r"(\{[^\{\}]+\})"
        AFTER_RECORD_REGEXPR = r"(\s*,\s*)"
        RECORD_SEQUENCE_REGEXPR = rf"({RECORD_REGEXPR}({AFTER_RECORD_REGEXPR}{RECORD_REGEXPR})*)"
        JSON_OUTPUT_REGEXPR = rf"\[\s*{RECORD_SEQUENCE_REGEXPR}?\s*\]"
        self.json_output_pattern = re.compile(JSON_OUTPUT_REGEXPR)

        if config.stop_words_enabled:
            self.stop_words_collection = generator.add_stop_words_collection(config.stop_words)
        else:
            self.stop_words_collection = 0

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
        messages = self.dialog_dao.get_last_messages(dialog_id, self.config.prev_count)
        result += f"{self.config.history_prefix}\n"
        for message in messages:
            if message.origin == DialogMessageOrigins.USER:
                msg_line = "П: "
            else:
                msg_line = "Р: "
            msg_line += message.content.strip() + "\n"
            result += msg_line
        result += "\n"
        return result

    def __make_question(self, incoming_requests : list[str]):
        result = f"{self.config.incoming_prefix}\n"
        for i in range(len(incoming_requests)):
            result += f"{i + 1}. {incoming_requests[i].strip()}\n"
        result += f"\n{self.config.output_prefix}\n"
        return result

    def __extract_json_output(self, response : str) -> str | None:
        result = self.json_output_pattern.search(response)
        if result is not None:
            return result.group()
        return None

    def split_request(self, dialog_id : int, incoming_requests : list[str]) -> list[RequestSplitSample]:
        """
        Метод для расчленения запросов. Не контролирует исключения DAO.
        """
        incoming_requests = RequestSplitter.__clear_incoming_requests(incoming_requests)
        if not incoming_requests:
            return []
        
        context = self.__make_context(dialog_id)
        question = self.__make_question(incoming_requests)
        response = self.generator.generate_text(self.config.system_prompt, context, question, self.stop_words_collection, False)
        json_output = self.__extract_json_output(response)
        had_validation_problems = False

        if json_output is not None:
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
                            print("При расчленении встречен элемент некорректного формата.")
                            had_validation_problems = True
            except json.JSONDecodeError:
                print("Не удалось извлечь JSON при расчленении.")
                had_validation_problems = True
                samples = []
        else:
            print("Не удалось найти JSON при расчленении.")
            had_validation_problems = True
            samples = []

        if had_validation_problems:
            print(f"Вывод LLM: {response}\n")

        return samples