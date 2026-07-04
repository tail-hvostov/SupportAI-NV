from abc import ABC, abstractmethod
from ..constants import *

class BaseQuanLinker(ABC):

    @abstractmethod
    def should_continue_message_processing(self, collected_count: int) -> bool:
        pass

    def link_questions_and_answers(self, messages: list) -> list:
        """
        Функция объединяет вопросы-ответы в группы.

        Алгоритм максимально тупой и дубовый:
        Если на один вопрос приходит несколько ответов, такая пара
        полностью отбрасывается. Сохраняются только те вопросы,
        на которые был дан ровно один ответ.

        На случай, если рейтинговая система взлетит, к паре
        прикрепляется время создания вопроса.

        Чем больше в армии дубов, тем крепче оборона...
        """
        if not messages:
            return []
        
        quans = []
        current_question = None
        current_answer = ""
        current_created_at = ""
        answer_count = 0
        
        for message in messages:
            author = message[COMMENT_AUTHOR]
            body = message[COMMENT_BODY]
            created_at = message[COMMENT_CREATED_AT]
            
            if author == AUTO_AUTHOR:
                if current_question is not None and answer_count == 1:
                    quans.append({
                        QUAN_QUESTION: current_question,
                        QUAN_ANSWER: current_answer,
                        QUAN_CREATED_AT: current_created_at
                    })
                
                current_question = body
                current_created_at = created_at
                current_answer = ""
                answer_count = 0
                if not self.should_continue_message_processing(len(quans)):
                    break
            else:
                if current_question is not None:
                    answer_count += 1
                    current_answer = body
        
        if current_question is not None and answer_count == 1:
            quans.append({
                QUAN_QUESTION: current_question,
                QUAN_ANSWER: current_answer,
                QUAN_CREATED_AT: current_created_at
            })
            
        return quans