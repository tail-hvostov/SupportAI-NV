from pydantic.dataclasses import dataclass
from support_ai.dao.dialog.base_dialog_dao import BaseDialogDAO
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

    def split_request(self, request : str) -> list[str]:
        return []