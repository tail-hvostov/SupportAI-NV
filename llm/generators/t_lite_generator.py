from llm.generators.base_generator import BaseGenerator, BaseGeneratorConfig
import torch
from llama_cpp import Llama
from config import settings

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
    stop_words_collections : dict[str, list[str]]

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
        self.stop_words_collections = {}

    def generate_text(self, system_prompt : str, context : str, question : str, collection_key : str = "") -> str:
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
            stop=self.stop_words_collections.get(collection_key, self.STANDARD_STOP_WORDS),
            temperature=self.temperature, 
            max_tokens=self.max_tokens
        )
        return str(output["choices"][0]["message"]["content"])
    
    def add_stop_words_collection(self, key : str, stop_words : list[str]):
        stop_words += self.STANDARD_STOP_WORDS
        self.stop_words_collections[key] = stop_words
    
    #Решил оставить пока
    def pure_generate(self, input_ids: torch.Tensor, **kwargs): 
        
        """
        !!!пока не используется 
        Метод генерирования нового текста на основе запроса (собственная генерация нейросети без дополнительной информации с Qdrant).
        Возвращает результат запроса.
        """
        
        return self.llm.generate(input_ids, **kwargs)
