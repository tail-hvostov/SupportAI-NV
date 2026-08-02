from pydantic.dataclasses import dataclass
from support_ai.llm.generators.base_generator import BaseGenerator
from support_ai.structs.dialog_quan import DialogQuan
from support_ai.structs.question_intents import QuestionIntents
import re

@dataclass
class IntentResolverConfig:
    system_prompt : str

class IntentResolver:
    generator : BaseGenerator
    config : IntentResolverConfig
    intent_pattern : re.Pattern

    def __init__(self, generator : BaseGenerator, config : IntentResolverConfig):
        self.generator = generator
        self.config = config
        self.intent_pattern = re.compile(IntentResolver.__make__intent_regexpr(), re.IGNORECASE)
    
    @staticmethod
    def __make__intent_regexpr() -> str:
        result = "INTENT:\\s*("
        delimiter = ""
        for intent in QuestionIntents:
            result += delimiter
            result += intent.value
            delimiter = "|"
        result += ")"
        return result

    @staticmethod
    def __get_context_for_intents(history : list[DialogQuan]) -> str:
        """
        Функция создания контекста для идентификации намерения пользователя.
        Вовращает контекст, который пойдет на вход модели.
        prompt - текстовое описание контекста (промпта).
        """
        prompt = "Контекст:\n"

        if history:
            prompt += "История сообщений:\n"
            for quan in history:
                prompt += quan.question + "\n" + quan.answer + "\n"
        return prompt
    
    def __parse_intent_response(self, raw_response: str) -> tuple[QuestionIntents, str | None]:
        """
        Парсит ответ классификатора интентов.
        
        Args:
            raw_response: Сырой ответ LLM в формате:
                INTENT: <один из типов намерений>
                QUERY: <переписанный запрос>
        
        Returns:
            (intent, rewritten_query) — интент и переписанный запрос
        """
        DEFAULT_INTENT = QuestionIntents.SEARCH
        DEFAULT_QUERY = None
        
        try:
            intent_match = self.intent_pattern.search(raw_response)
            if not intent_match:
                print(f"Failed to parse INTENT from: {raw_response!r}")
                return DEFAULT_INTENT, DEFAULT_QUERY
            
            intent = QuestionIntents(intent_match.group(1).upper())
            
            query_match = re.search(r"QUERY:\s*(.+)", raw_response, re.IGNORECASE)
            if not query_match:
                print(f"Failed to parse QUERY from: {raw_response!r}")
                return intent, DEFAULT_QUERY
            
            query = query_match.group(1).strip()
            
            if not query:
                print(f"Empty QUERY in response: {raw_response!r}")
                return intent, DEFAULT_QUERY
            
            return intent, query
        
        except (ValueError, AttributeError) as e:
            print(f"Error parsing intent response: {e}, raw: {raw_response!r}")
            return DEFAULT_INTENT, DEFAULT_QUERY

    def discover_question_intent(self, question : str, history : list[DialogQuan]) -> DialogQuan:
        if history:
            context = IntentResolver.__get_context_for_intents(history)
            output = self.generator.generate_text(self.config.system_prompt, context, question)
            intent, rewritten_message = self.__parse_intent_response(output)
            return DialogQuan(question, "", intent, rewritten_message)
        return DialogQuan(question, "", QuestionIntents.SEARCH, None)