from pydantic import Field, model_validator
from pydantic.dataclasses import dataclass
from support_ai.structs.question_intents import QuestionIntents

@dataclass
class DialogQuan:
    question : str
    answer : str
    question_intent : QuestionIntents
    extended_question : str | None = Field(default=None, description="Поле иногда заполняется в длинных диалогах. "
                                                                    "Содержит расширенный системой вопрос пользователя. " 
                                                                    "Может быть использован для ручных ответов на вопросы.")
    
    @model_validator(mode="after")
    def check_extended_question_presence(self) -> 'DialogQuan':
        target_intents = {QuestionIntents.FOLLOWUP, QuestionIntents.REGENERATE}
        if (self.question_intent in target_intents) and (self.extended_question is None):
            raise ValueError(
                f"Поле 'extended_question' не должно быть None, "
                f"когда 'question_intent' входит в '{target_intents}'"
            )
        return self