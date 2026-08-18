from support_ai.llm.generators.base_generator import BaseGenerator, BaseGeneratorConfig
from llama_cpp import Llama
from support_ai.config import settings

class TLiteGeneratorConfig(BaseGeneratorConfig):
    n_gpu_layers : int = -1
    n_ctx : int = 0
    temperature : float = 0.1
    max_tokens : int = 512
    main_gpu : int = 0

class TLiteGenerator(BaseGenerator):
    llm : Llama
    temperature : float
    max_tokens : int
    stop_words_collections : list[list[str]]

    STANDARD_STOP_WORDS : list[str] = ["[INST]", "[/INST]"]

    def __init__(self):
        """
        Реализация генератора на основе TLite.
        Я пока не разбирался, как оно работает и скопировал методы
        из старого проекта с минимальными изменениями.
        """
        config = TLiteGeneratorConfig.model_validate(settings.get("tlite_generator") or {})

        #verbose - отображение логов (В данном случае нету)
        self.llm = Llama(
            model_path=config.model_path,
            n_gpu_layers=config.n_gpu_layers,
            n_ctx=config.n_ctx,
            verbose = False,
            main_gpu=config.main_gpu
        )
        self.temperature = config.temperature
        self.max_tokens = config.max_tokens
        self.stop_words_collections = [self.STANDARD_STOP_WORDS]

    def generate_text(self, system_prompt : str, context : str, question : str, collection_key : int = 0, sampling_enabled : bool = True) -> str:
        if (collection_key < 0) or (collection_key >= len(self.stop_words_collections)):
            collection_key = 0
        output = self.llm.create_chat_completion(
            messages=[
                {
                    "role": "system", 
                    "content": system_prompt
                },
                {
                    "role": "system",
                    "content": context
                },
                {
                    "role": "user",
                    "content": question
                },
            ],
            stop=self.stop_words_collections[collection_key],
            temperature=self.temperature if sampling_enabled else 0.0, 
            max_tokens=self.max_tokens
        )
        return str(output["choices"][0]["message"]["content"])
    
    def add_stop_words_collection(self, stop_words : list[str]) -> int:
        stop_words += self.STANDARD_STOP_WORDS
        self.stop_words_collections.append(stop_words)
        return len(self.stop_words_collections) - 1
