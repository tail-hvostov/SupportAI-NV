import ijson
import json
from .heuristics.comment_filters.time_comment_juror import TimeCommentJuror
from .heuristics.comment_filters.keyword_comment_juror import KeywordCommentJuror
from .heuristics.comment_filters.conf_comment_juror import ConfCommentJuror
from .heuristics.comment_filters.base_comment_juror import BaseCommentJuror
from .heuristics.quan_filters.base_quan_juror import BaseQuanJuror
from .heuristics.quan_filters.anti_vietnam_quan_juror import AntiVietnamQuanJuror
from .heuristics.quan_filters.keyword_quan_juror import KeywordQuanJuror
from .heuristics.contents_filters.contents_filter import purify_message_contents
from .constants import *
from .quan_linkers.base_quan_linker import BaseQuanLinker
from .quan_linkers.full_quan_linker import FullQuanLinker
from .quan_linkers.only_first_quan_linker import OnlyFirstQuanLinker
from pydantic import BaseModel

class IssueTrialOptions(BaseModel):
    only_first_quans : bool = True
    confidential_included : bool = True

class IssueTrial:
    QUAN_JURORS : list[BaseQuanJuror] = [AntiVietnamQuanJuror(), KeywordQuanJuror()]

    comment_jurors : list[type[BaseCommentJuror]]
    quan_linker : BaseQuanLinker

    @staticmethod
    def is_issue_automatic(issue) -> bool:
        """
        Функция проверяет происхождение issue без учёта комментариев
        """
        text = issue[RECORD_DESCRIPTION]
        return (text is None) or (("ФИО – " not in text) and ("**ФИО** – " not in text))

    #Я подумал, что это хороший способ извлекать содержимое исходного вопроса
    @staticmethod
    def __extract_text_before_fio(text: str) -> str:
        """
        Находит последнее вхождение 'ФИО – ' или '**ФИО** – ' 
        и возвращает весь текст до этой подстроки, обрезая пробелы по краям.
        """
        if not isinstance(text, str):
            return ""

        target1 = "ФИО – "
        target2 = "**ФИО** – "

        idx1 = text.rfind(target1)
        idx2 = text.rfind(target2)
        last_idx = max(idx1, idx2)
        if last_idx == -1:
            return text.strip()
        return text[:last_idx].strip()

    def __init__(self, options : IssueTrialOptions):
        """
        Класс, отвечающий за фильтрацию.
        """
        if options.only_first_quans:
            self.quan_linker = OnlyFirstQuanLinker()
        else:
            self.quan_linker = FullQuanLinker()
        if options.confidential_included:
            self.comment_jurors = [TimeCommentJuror, KeywordCommentJuror]
        else:
            self.comment_jurors = [ConfCommentJuror]

    def __extract_messages(self, record) -> list:
        """
        Функция, упрощающая структуру записи из Gitlab.

        Из сообщений выкидываются лишние поля.
        Первый вопрос включается в массив сообщений.
        Автоматические сообщения отфильтровываются и отбрасываются.
        Последовательные сообщения от одних и тех же авторов объединяются.
        Тела сообщений освобождаются от некоторых нежелательных элементов.

        Функция возвращает массив сообщений. В каждом сообщении есть автор, содержание и дата создания.
        """
        comment_jurors : list[BaseCommentJuror] = [cl(record) for cl in self.comment_jurors]

        messages : list = []
        messages.append({
            COMMENT_AUTHOR: record[RECORD_AUTHOR],
            COMMENT_BODY: purify_message_contents(IssueTrial.__extract_text_before_fio(record[RECORD_DESCRIPTION])),
            COMMENT_CREATED_AT: record[RECORD_CREATED_AT]
        })
        prev_message = messages[0]
        for comment in reversed(record[RECORD_COMMENTS]):
            is_good = not comment[COMMENT_SYSTEM]
            for juror in comment_jurors:
                #Мб для корректной работы следовало бы не разрывать цикл... Я хз
                if not is_good:
                    break
                is_good = juror.evaluate_message(comment)

            if is_good:
                if comment[COMMENT_AUTHOR] == prev_message[COMMENT_AUTHOR]:
                    prev_message[COMMENT_BODY] += ' ' + purify_message_contents(comment[COMMENT_BODY])
                else:
                    pure_message = {
                        COMMENT_AUTHOR: comment[COMMENT_AUTHOR],
                        COMMENT_BODY: purify_message_contents(comment[COMMENT_BODY]),
                        COMMENT_CREATED_AT : comment[COMMENT_CREATED_AT]
                    }
                    messages.append(pure_message)
                    prev_message = pure_message
        if len(messages) < 2:
            return []

        return messages

    def __filter_quans(self, quans : list) -> list:
        """
        Функция прогоняет вопросы-ответы через набор фильтров
        и возвращает список вопросов-ответов, признанных годными.
        """
        if not quans:
            return []
        
        final_quans : list = []
        for quan in quans:
            is_valid = True
            for juror in self.QUAN_JURORS:
                if not juror.evaluate_quan(quan):
                    is_valid = False
                    break
            if is_valid:
                final_quans.append(quan)
        return final_quans

    def purify_issue(self, record : dict) -> list:
        """
        Функция для преобразования записей из Gitlab в пригодный
        для сохранения в БД вид.

        Чтобы можно было оптимизировать скрипт для Gitlab,
        is_issue_automatic нужно вызывать отдельно.
        """
        messages = self.__extract_messages(record)
        quans = self.quan_linker.link_questions_and_answers(messages)
        quans = self.__filter_quans(quans)
        return quans

def main():
    INPUT_FILE = "datasets/gitlab_tasks.json"
    OUTPUT_FILE = "datasets/output.json"

    with open(OUTPUT_FILE, "w", encoding="utf-8") as out_f:
        out_f.write("[\n")
        first = True
        
        with open(INPUT_FILE, "rb") as in_f:
            trial = IssueTrial(IssueTrialOptions())
            for record in ijson.items(in_f, "item"):
                if not IssueTrial.is_issue_automatic(record):
                    for item in trial.purify_issue(record):
                        if not first:
                            out_f.write(",\n")
                        json.dump(item, out_f, ensure_ascii=False, indent=4)
                        first = False
                    
        out_f.write("\n]\n")

if __name__ == "__main__":
    main()