from pydantic.dataclasses import dataclass
from support_ai.llm.generators.base_generator import BaseGenerator

@dataclass
class RequestSplitterConfig:
    system_prompt : str

class RequestSplitter:
    generator : BaseGenerator
    config : RequestSplitterConfig

    def __init__(self, generator : BaseGenerator, config : RequestSplitterConfig):
        """
        Класс, отвечающий за расчленение запросов и отбрасывание ненужных частей.
        """
        self.generator = generator
        self.config = config

    def split_request(self, request : str) -> list[str]:
        return []