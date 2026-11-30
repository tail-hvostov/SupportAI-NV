from enum import Enum
import asyncio
import random
from pydantic import BaseModel, Field
import datetime
import math
from support_ai.dao.dao_exceptions import DAOObjectNotFoundException
from support_ai.dao.dialog.base_dialog_dao import BaseDialogDAO
from support_ai.dao.dialog.structs import (
    Dialog,
    DialogMessage,
    DialogMessageOrigins,
    DialogStates,
    DialogSubanswer
)
from support_ai.dao.quan.base_quan_dao import BaseQuanDAO
from support_ai.dao.quan.structs import Quan, SignedQuan
from support_ai.gitlab.base_loader import BaseGitlabLoader, GitlabLoaderException
from support_ai.gitlab.file_loader import FileGitlabLoader
from support_ai.gitlab.issue_trial.issue_trial import IssueTrialOptions
from support_ai.gitlab.remote_loader import RemoteGitlabLoader
from support_ai.llm.encoders.base_encoder import BaseEncoder
from support_ai.llm.generators.base_generator import BaseGenerator
from support_ai.llm.rerankers.base_reranker import BaseReranker
from support_ai.rag.answer_comparator import AnswerComparator, AnswerComparatorConfig
from support_ai.rag.context import get_context, get_context_to_update
from support_ai.rag.dtos import (
    RAGAskOptions,
    RAGAskResponse,
    RAGDialogMessage,
    RAGDialogMessageOrigins,
    RAGPushMessagesOptions,
    RAGQueryDialogOptions,
    RAGQueryDialogResponse,
    RAGRegenerateOptions,
    RAGRegenerateStrategies,
    RAGReviewSubanswerMark,
    RAGSubanswer,
    RAGDialogStates,
    RAGReviewOptions,
    RAGReviewParagraph,
    RAGReviewResponse,
    RAGReviewSubanswer
)
from support_ai.rag.intent_resolver import IntentResolver, IntentResolverConfig
from support_ai.rag.quan_compression import compress_quans
from support_ai.rag.request_splitter import RequestSplitter, RequestSplitterConfig
from support_ai.structs.dialog_quan import DialogQuan
from support_ai.structs.question_intents import QuestionIntents
from support_ai.web.service_exceptions import ServiceConflictException, ServiceFailedDependencyException, ServiceObjectNotFoundException

IDS_FIELD_DESCRIPTION = "Список ключей использованных вопросов-ответов. " \
                        "Их порядок важен. Возвращается методами, " \
                        "генерирующими ответы и не хранится на сервере."
ATTEMPT_FIELD_DESCRIPTION = "Номер попытки, обновляемый сервером."

class RAGChatReply(BaseModel):
    result : DialogQuan
    ids : list[str] = Field(description=IDS_FIELD_DESCRIPTION)
    attempt : int = Field(ge=0, default=0, description=ATTEMPT_FIELD_DESCRIPTION)

class RAGGitlabLoadingOptions(IssueTrialOptions):
    compression_needed : bool = True
    compression_threshold : float | None = Field(default=None, gt=0.0, lt=1.0)

class RAGConfig(BaseModel):
    encoder_top_limit : int
    get_top_limit : int
    encoder_threshold : float
    reranker_threshold : float
    update_quans_threshold : float
    system_prompt : str
    intents : IntentResolverConfig
    request_split : RequestSplitterConfig
    answer_comp: AnswerComparatorConfig
    manual_rating : float
    llm_rating : float
    rating_importance : float
    rating_sigmoid_multiplier : float = 1.0 / 3
    min_get_rating : float
    approvement_bonus : float = 1
    approvement_bonus_degradation : float = 0.3
    regeneration_fine : float = 3
    regeneration_fine_degradation : float = 0.4
    replaced_fine : float = 4
    mistake_fine_degradation : float = 0.4
    max_rating : float
    min_rating : float
    date_decay : float = 0.005
    compression_threshold : float = 0.8
    no_answer_response : str
    clarify_response : str

class RAGRegenerationStrategies(str, Enum):
    FINE = "fine"
    SHIFT = "shift"

class RAGDialogSession(BaseModel):
    history : list[DialogQuan] = Field(default=[], description="Массив сообщений из диалога с поддержкой. "
                                                                "Формируется на клиенте. Включает высказывания "
                                                                "с обеих сторон в порядке их отправления. "
                                                                "Последний вопрос сюда включаться не должен.")
    prev_ids : list[str] = Field(default=[], description=IDS_FIELD_DESCRIPTION)

class RAGRegenerationOptions(RAGDialogSession):
    prev_result : DialogQuan = Field(description="Результат предыдущей попытки генерации. Не включается в history")
    prev_ids : list[str] = Field(description=IDS_FIELD_DESCRIPTION)
    strategy : RAGRegenerationStrategies = RAGRegenerationStrategies.FINE
    attempt : int = Field(ge=0, default=0, description=ATTEMPT_FIELD_DESCRIPTION)

class RAG:
    """Основной класс RAG-системы."""

    generator : BaseGenerator
    encoder : BaseEncoder
    reranker : BaseReranker | None
    quan_dao : BaseQuanDAO
    dialog_dao : BaseDialogDAO
    sys_prompt : str
    config : RAGConfig
    intent_resolver : IntentResolver
    request_splitter : RequestSplitter
    answer_comparator : AnswerComparator
    stop_words_collection : int

    def __init__(self, generator : BaseGenerator, encoder : BaseEncoder,
                 reranker : BaseReranker | None, quan_dao : BaseQuanDAO,
                 dialog_dao : BaseDialogDAO, config : RAGConfig):
        self.config = config
        self.generator = generator
        self.encoder = encoder
        self.reranker = reranker
        self.quan_dao = quan_dao
        self.dialog_dao = dialog_dao
        self.sys_prompt = self.config.system_prompt.strip()
        self.intent_resolver = IntentResolver(generator, self.config.intents)
        self.request_splitter = RequestSplitter(generator, dialog_dao, self.config.request_split)
        self.answer_comparator = AnswerComparator(encoder, self.config.answer_comp)

        self.stop_words_collection = generator.add_stop_words_collection(["Вопрос пользователя:", "Конец ответа", "Пример"])

    def change_sys_prompt(self, prompt: str):
        """
        Метод, который изменяет системный промпт на новый.
        prompt - новый системный промпт в формате строки (str).
        """
        self.sys_prompt = prompt

    @staticmethod
    def __format_encoder_passage(quan : Quan) -> str:
        return f"{quan.question}\n{quan.answer}"

    def add_answers(self, questions: list[str], answers: list[str]):
        """
        Метод, который добавляет новые вопрос-ответы в векторную базу данных.
        questions - вопросы в формате массива numpy
        answers - ответы в формате массива numpy
        """
        quans = [
            Quan(question, answer, self.config.manual_rating, datetime.date.today())
            for question, answer in zip(questions, answers)
        ]
        passages = [RAG.__format_encoder_passage(quan) for quan in quans]
        vecs = self.encoder.encode_passage(passages)
        self.quan_dao.add_data(vecs, quans)
    
    def __normalize_rating_sigmoid(self, rating: float) -> float:
        return 1 / (1 + math.exp(-rating * self.config.rating_sigmoid_multiplier))
    
    def __calc_date_decay_multiplier(self, last_update : datetime.date) -> float:
        days = (datetime.date.today() - last_update).days
        return math.exp(-days * self.config.date_decay)

    def __calc_score_with_rating(self, cosine : float, rating : float, last_update : datetime.date) -> float:
        return cosine * (1 - self.config.rating_importance) + self.config.rating_importance \
                * self.__normalize_rating_sigmoid(rating) * self.__calc_date_decay_multiplier(last_update)
    
    @staticmethod
    def __format_reranker_passage(quan : Quan) -> str:
        return f"Вопрос:\n{quan.question}\nОтвет:\n{quan.answer}"
    
    @staticmethod
    def __extract_actual_history(history : list[DialogQuan]) -> list[DialogQuan]:
        for i in range(len(history) - 1, -1, -1):
            if history[i].question_intent == QuestionIntents.SEARCH:
                return history[i:]
        return history
    
    def __make_chat_reply(self, dialog_id : int, question : str, similar_ans : list[SignedQuan]) -> DialogSubanswer:
        """
        Генерирует ответ на запрос либо возвращает стандартный,
        если нет похожих вопросов-ответов.
        """
        if not similar_ans:
            answer = self.config.no_answer_response
            return DialogSubanswer(0, dialog_id, question, answer, [])
        
        similar_quans = []
        print("\n\nПОХОЖИЕ ВОПРОСЫ-ОТВЕТЫ:\n")
        for ans in similar_ans:
            similar_quans.append(ans.quan)
            print(ans, end="\n\n")

        context = get_context(similar_quans)
        answer = self.generator.generate_text(self.sys_prompt, context, question, self.stop_words_collection)
        return DialogSubanswer(0, dialog_id, question, answer, [i.id for i in similar_ans])
    
    def __retrieve_similar_answers(self, question : str) -> list[SignedQuan]:
        input_ids = self.encoder.encode_query(question)
        similar_ans = self.quan_dao.search_data(input_ids, self.config.encoder_top_limit,
                                          self.config.encoder_threshold, self.config.min_get_rating)
        return similar_ans
    
    def __rerank_similar_answers(self, question : str, similar_ans : list[SignedQuan]) -> list[SignedQuan]:
        if (self.reranker is not None) and similar_ans:
            reranker_passages = [RAG.__format_reranker_passage(item.quan) for item in similar_ans]
            reranker_scores = self.reranker.rerank_documents(question, reranker_passages)
            new_similar_ans = []
            for db_quan, score in zip(similar_ans, reranker_scores):
                if score >= self.config.reranker_threshold:
                    db_quan.score = score
                    new_similar_ans.append(db_quan)
            return new_similar_ans
        return similar_ans
    
    def __rerate_similar_answers(self, similar_ans : list[SignedQuan]) -> list[SignedQuan]:
        if similar_ans:
            for ans in similar_ans:
                ans.score = self.__calc_score_with_rating(ans.score, ans.quan.rating, ans.quan.rating_updated)
            return sorted(similar_ans, key=lambda x: x.score, reverse=True)
        return similar_ans
    
    def __answer_full_search(self, dialog_id : int, question : str) -> DialogSubanswer:
        similar_ans = self.__retrieve_similar_answers(question)
        similar_ans = self.__rerank_similar_answers(question, similar_ans)
        similar_ans = self.__rerate_similar_answers(similar_ans)
        similar_ans = similar_ans[:self.config.get_top_limit]
        return self.__make_chat_reply(dialog_id, question, similar_ans)

    @staticmethod
    def __dialog_state_to_outer(state : DialogStates) -> RAGDialogStates:
        return RAGDialogStates.AWAIT_ASKING if state == DialogStates.AWAIT_REQUESTS else RAGDialogStates.REVIEW

    @staticmethod
    def __dialog_message_origin_to_outer(origin : DialogMessageOrigins) -> RAGDialogMessageOrigins:
        return RAGDialogMessageOrigins.USER if origin == DialogMessageOrigins.USER else RAGDialogMessageOrigins.SUPPORT

    @staticmethod
    def __dialog_message_origin_to_inner(origin : RAGDialogMessageOrigins) -> DialogMessageOrigins:
        return DialogMessageOrigins.USER if origin == RAGDialogMessageOrigins.USER else DialogMessageOrigins.SUPPORT
    
    def __get_answer(self, question : str, session : RAGDialogSession) -> RAGChatReply:
        actual_history = self.__extract_actual_history(session.history)
        result = self.intent_resolver.discover_question_intent(question, actual_history)
        print(f"Обнаружен интент: {result.question_intent}.")

        #Квен ещё предлагал делать "якорные" id, но я себя таким не утруждал
        match result.question_intent:
            case QuestionIntents.SEARCH:
                subans = self.__answer_full_search(0, result.question)
            case QuestionIntents.FOLLOWUP:
                subans = self.__answer_full_search(0, result.question)
            case QuestionIntents.REGENERATE:
                similar_ans = self.quan_dao.search_by_ids(session.prev_ids)
                subans = self.__make_chat_reply(0, result.question, similar_ans)
        quan = DialogQuan(subans.question, subans.answer, QuestionIntents.SEARCH)
        return RAGChatReply(
            result=quan,
            ids=subans.quan_ids,
        )

    def __validate_quan_rating(self, quan : Quan):
        if quan.rating > self.config.max_rating:
            quan.rating = self.config.max_rating
        if quan.rating < self.config.min_rating:
            quan.rating = self.config.min_rating

    def __inc_quan_bonuses(self, quans : list[Quan], bonus : float, answer : str):
        """
        Метод обновляет значение в датаклассах.
        Он не обращается к DAO.
        """
        rewards = self.answer_comparator.compare(answer, quans)
        for quan, reward in zip(quans, rewards):
            final_reward = reward * bonus
            quan.rating += final_reward
            quan.rating_updated = datetime.date.today()

    def __process_subanswer_marks(self, subanswer_map : dict[int, DialogSubanswer], marked_subanswers : list[RAGReviewSubanswer]):
        if subanswer_map and marked_subanswers:
            example_ids : set[str] = set([])
            for subans in subanswer_map.values():
                example_ids.update(subans.quan_ids)
            original_quans = self.quan_dao.search_by_ids(list(example_ids))
            quan_map = {i.id : Quan(i.quan.question, i.quan.answer, i.quan.rating, i.quan.rating_updated) for i in original_quans}

            changed_quans : set[str] = set()
            for marked_subans in marked_subanswers:
                dao_subans = subanswer_map[marked_subans.subans_id]
                if dao_subans.quan_ids:
                    match marked_subans.mark:
                        case RAGReviewSubanswerMark.CONFIRMED:
                            continue
                        case RAGReviewSubanswerMark.APPROVED:
                            bonus = self.config.approvement_bonus
                        case RAGReviewSubanswerMark.REPLACED:
                            bonus = -self.config.replaced_fine
                    
                    quan_ids = dao_subans.quan_ids
                    changed_quans.update(quan_ids)
                    quans = [quan_map[i] for i in quan_ids]
                    self.__inc_quan_bonuses(quans, bonus, dao_subans.answer)

                if (marked_subans.mark == RAGReviewSubanswerMark.REPLACED) and (marked_subans.correct_question is not None) \
                        and (marked_subans.correct_answer is not None):
                    self.add_answers(
                        [marked_subans.correct_question],
                        [marked_subans.correct_answer]
                    )
            for quan_id in changed_quans:
                quan = quan_map[quan_id]
                self.__validate_quan_rating(quan)
                self.quan_dao.update_answer(quan_id, quan)

    def ask(self, options : RAGAskOptions) -> RAGAskResponse:
        """
        Метод, принимающий новые запросы от пользователя в указанном диалоге.
        Переводит диалог из состояния AWAIT_ASKING в SUBANSWER_REVIEW.
        """
        try:
            if options.dialog_id is None:
                dialog = self.dialog_dao.create_dialog(Dialog(0, DialogStates.AWAIT_REQUESTS, 0))
            else:
                dialog = self.dialog_dao.get_dialog(options.dialog_id)

            if dialog.state != DialogStates.AWAIT_REQUESTS:
                raise ServiceConflictException("This dialog is not awaiting requests.")

            dialog.state = DialogStates.REVIEW
            dialog.msg_stack = len(options.incoming_requests)
            self.dialog_dao.update_dialog(dialog)

            subrequests = self.request_splitter.split_request(dialog.dialog_id, options.incoming_requests)
            new_messages = [DialogMessage(0, dialog.dialog_id, i, DialogMessageOrigins.USER) for i in options.incoming_requests]
            self.dialog_dao.add_messages(dialog.dialog_id, new_messages)

            subanswers : list[DialogSubanswer] = []
            for request in subrequests:
                if request.clarify:
                    subanswers.append(DialogSubanswer(0, dialog.dialog_id, request.text, self.config.clarify_response, []))
                else:
                    subanswer = self.__answer_full_search(dialog.dialog_id, request.text)
                    subanswers.append(subanswer)
            self.dialog_dao.set_subanswers(dialog.dialog_id, subanswers)
            
            return RAGAskResponse(dialog.dialog_id, RAGDialogStates.REVIEW, [RAGSubanswer(ans.dialog_id, ans.question, ans.answer) for ans in subanswers])
        except DAOObjectNotFoundException as e:
            raise ServiceObjectNotFoundException(e.message)

    def review(self, options : RAGReviewOptions) -> RAGReviewResponse:
        """
        Метод для оценки промежуточных ответов.
        Переводит диалог из состояния SUBANSWER_REVIEW в REVIEW.
        Для получения позитивного результата необходима оценка или отмена каждого из предоставленных ask ответов.
        """
        try:
            dialog = self.dialog_dao.get_dialog(options.dialog_id)
            if dialog.state != DialogStates.REVIEW:
                raise ServiceConflictException("This dialog is not awaiting review.")

            subanswers = self.dialog_dao.get_subanswers(options.dialog_id)
            expected_subans_ids = set([i.subans_id for i in subanswers])
            actual_subans_ids = set([i.subans_id for i in options.content if isinstance(i, RAGReviewSubanswer)])
            if not expected_subans_ids.issuperset(actual_subans_ids):
                raise ServiceConflictException("Wrong subanswer ids.")

            subanswer_map = {subans.subans_id: subans for subans in subanswers}
            dialog.state = DialogStates.AWAIT_REQUESTS
            dialog.msg_stack = 0
            self.dialog_dao.update_dialog(dialog)

            full_answer = ""
            delimiter = ""
            for item in options.content:
                full_answer += delimiter
                delimiter = "\n"
                if isinstance(item, RAGReviewParagraph):
                    full_answer += item.text
                else:
                    if item.correct_answer is None:
                        full_answer += subanswer_map[item.subans_id].answer
                    else:
                        full_answer += item.correct_answer
            self.__process_subanswer_marks(subanswer_map, [i for i in options.content if isinstance(i, RAGReviewSubanswer)])

            self.dialog_dao.add_messages(options.dialog_id, [DialogMessage(0, options.dialog_id, full_answer, DialogMessageOrigins.SUPPORT)])
            self.dialog_dao.set_subanswers(dialog.dialog_id, [])
            return RAGReviewResponse(options.dialog_id, RAGDialogStates.AWAIT_ASKING, full_answer)
        except DAOObjectNotFoundException as e:
            raise ServiceObjectNotFoundException(e.message)

    def query_dialog(self, options : RAGQueryDialogOptions) -> RAGQueryDialogResponse:
        """
        Метод для проверки состояния диалога.
        """
        try:
            dialog = self.dialog_dao.get_dialog(options.dialog_id)
            dialog_state = RAG.__dialog_state_to_outer(dialog.state)

            subanswers = None
            if options.include_subanswers and (dialog.state == DialogStates.REVIEW):
                raw_subanswers = self.dialog_dao.get_subanswers(dialog.dialog_id)
                subanswers = [RAGSubanswer(i.subans_id, i.question, i.answer) for i in raw_subanswers]

            messages = None
            if options.include_messages:
                if (options.message_count is None) or (options.message_count > 0):
                    messages = [RAGDialogMessage(i.content, RAG.__dialog_message_origin_to_outer(i.origin))
                                for i in self.dialog_dao.get_last_messages(options.dialog_id, options.message_count)]
                else:
                    messages = []

            return RAGQueryDialogResponse(options.dialog_id, dialog_state, subanswers, messages)
        except DAOObjectNotFoundException as e:
            raise ServiceObjectNotFoundException(e.message)

    def push_messages(self, options : RAGPushMessagesOptions):
        """
        Метод для добавления сообщения в диалог.
        Диалог должен быть в состоянии AWAIT_ASKING.
        """
        try:
            dialog = self.dialog_dao.get_dialog(options.dialog_id)
            if dialog.state != DialogStates.AWAIT_REQUESTS:
                raise ServiceConflictException("Dialog must await new requests.")

            new_messages = [DialogMessage(0, dialog.dialog_id, i.content, RAG.__dialog_message_origin_to_inner(i.origin)) for i in options.messages]
            self.dialog_dao.add_messages(dialog.dialog_id, new_messages)
        except DAOObjectNotFoundException as e:
            raise ServiceObjectNotFoundException(e.message)

    def reset_dialog(self, dialog_id : int):
        """
        Метод для сброса диалога в состояние AWAIT_ASKING из любого другого.
        Метод откатывает промежуточные ответы и сообщения, добавленные ask.
        """
        try:
            dialog = self.dialog_dao.get_dialog(dialog_id)
            if dialog.state != DialogStates.AWAIT_REQUESTS:
                self.dialog_dao.set_subanswers(dialog_id, [])
                self.dialog_dao.pop_messages(dialog_id, dialog.msg_stack)
                
                dialog.state = DialogStates.AWAIT_REQUESTS
                dialog.msg_stack = 0
                self.dialog_dao.update_dialog(dialog)
        except DAOObjectNotFoundException as e:
            raise ServiceObjectNotFoundException(e.message)

    def regenerate(self, options : RAGRegenerateOptions) -> RAGSubanswer:
        """
        Метод для перегенерации отдельных промежуточных ответов.
        """
        try:
            subans = self.dialog_dao.get_subanswer(options.subans_id)
            question = subans.question if options.correct_question is None else options.correct_question

            if options.strategy == RAGRegenerateStrategies.FINE:
                db_quans = self.quan_dao.search_by_ids(subans.quan_ids)
                quans = [i.quan for i in db_quans]
                self.__inc_quan_bonuses(quans, -self.config.regeneration_fine, subans.answer)
                for quan in db_quans:
                    self.__validate_quan_rating(quan.quan)
                    self.quan_dao.update_answer(quan.id, quan.quan)
                new_subans = self.__answer_full_search(subans.dialog_id, question)
            else:
                quans = self.quan_dao.search_by_ids(subans.quan_ids)
                random.shuffle(quans)
                new_subans = self.__make_chat_reply(subans.dialog_id, question, quans)
            
            new_subans.subans_id = subans.subans_id
            self.dialog_dao.update_subanswer(new_subans)
            return RAGSubanswer(new_subans.subans_id, new_subans.question, new_subans.answer)
        except DAOObjectNotFoundException as e:
            raise ServiceObjectNotFoundException(e.message)
    
    def wipe(self):
        """
        Метод, который очищает векторную базу данных.
        """
        self.quan_dao.wipe()

    def __parse_gitlab(self, loader : BaseGitlabLoader, options : RAGGitlabLoadingOptions):
        try:
            print("Загрузка данных")
            quans = asyncio.run(loader.convert())
            print(f"Извлечено {len(quans)} вопросов-ответов")
            if quans:
                print("Вычисление векторов")
                passages = [RAG.__format_encoder_passage(quan) for quan in quans]
                vecs = self.encoder.encode_passage(passages)
                del passages
                if options.compression_needed:
                    print("Сжатие набора вопросов-ответов")
                    vecs, quans = compress_quans(
                        vecs, quans,
                        options.compression_threshold
                        if options.compression_threshold is not None
                        else self.config.compression_threshold
                    )
                    print(f"Осталось {len(quans)} вопросов-ответов")
                print("Занесение данных в Qdrant")
                self.quan_dao.add_data(vecs, quans)
        except GitlabLoaderException as e:
            raise ServiceFailedDependencyException(e.message)

    def parse_remote_gitlab(self, url: str, token : str, options : RAGGitlabLoadingOptions):
        """
        Метод, который парсит вопрос-ответы из gitlab и заносит их в Qdrant.
        url - ссылка на gitlab
        token - токен gitlab
        """
        loader = RemoteGitlabLoader(url, token, self.config.manual_rating, options)
        self.__parse_gitlab(loader, options)

    def parse_gitlab_from_file(self, file_path : str, options : RAGGitlabLoadingOptions):
        """
        Метод, который парсит вопросы-ответы в указанном файле и заносит их в Qdrant
        """
        loader = FileGitlabLoader(file_path, self.config.manual_rating, options)
        self.__parse_gitlab(loader, options)

    def update_quan_group(self, question: str, answer: str, n_question: int):
        """
        Метод по обновлению ответов в вопросах со схожей темой.

        question - вопрос пользователя, тип строки (str).
        answer - ответ на вопрос, тип строка (str).
        n_question - количество вопросов, которые мы хотим изменить, тип int.
        """
        input_ids = self.encoder.encode_query(question)
        similar_results = self.quan_dao.search_data(input_ids, n_question, self.config.update_quans_threshold)
        self.quan_dao.remove_by_ids([i.id for i in similar_results])

        new_questions : list[str] = []
        new_answers : list[str] = []
        for result in similar_results:
            old_question = result.quan.question
            old_answer = result.quan.answer

            context = get_context_to_update(
                answer,
                old_question,
                old_answer
            )

            new_answer = self.generator.generate_text(self.sys_prompt, context, question, self.stop_words_collection)
            new_questions.append(old_question)
            new_answers.append(new_answer)
        
        self.add_answers(new_questions, new_answers)

    def update_quan(self, question: str, answer: str):
        """
        Метод, который обновляет конкретный вопрос. Обновление идет только ответа, вопрос остается тем же.

        question - вопрос, ответ которго надо изменить
        answer - новый ответ на вопрос
        """
        point = self.quan_dao.search_by_question(question)
        if point:
            self.quan_dao.remove_by_ids([point.id])
            self.add_answers([question], [answer])
        else:
            print("Such question was not found in the database.")
            raise ServiceObjectNotFoundException("Such question was not found in the database.")
    
    def __reward_quans(self, ids : list[str], bonus : float, degradation : float, is_positive : bool):
        if not is_positive:
            bonus = -bonus
            degradation = -degradation
        quans = self.quan_dao.search_by_ids(ids)
        for dbquan in quans:
            quan = dbquan.quan
            quan.rating = quan.rating + bonus
            if quan.rating > self.config.max_rating:
                quan.rating = self.config.max_rating
            if quan.rating < self.config.min_rating:
                quan.rating = self.config.min_rating
            quan.rating_updated = datetime.date.today()
            self.quan_dao.update_answer(dbquan.id, quan)

            #Защита от переполнения.
            #Если бонус сохраняет знак, то произведение положительное.
            #Если изменяет, то произведение отрицательное
            next_bonus = bonus - degradation
            if next_bonus * bonus <= 0:
                break
            else:
                bonus = next_bonus
    
    def __regenerate_with_shift(self, prev_result : DialogQuan, prev_ids : list[str]) -> RAGChatReply:
        db_quans = self.quan_dao.search_by_ids(prev_ids)
        db_quans = db_quans[1:] + db_quans[:1]
        subans = self.__make_chat_reply(0, prev_result.question, db_quans)
        quan = DialogQuan(subans.question, subans.answer, QuestionIntents.SEARCH)
        return RAGChatReply(
            result=quan,
            ids=subans.quan_ids,
        )
    
    def regenerate_answer(self, options : RAGRegenerationOptions) -> RAGChatReply:
        match options.strategy:
            case RAGRegenerationStrategies.FINE:
                self.__reward_quans(
                    ids=options.prev_ids,
                    bonus=self.config.regeneration_fine,
                    degradation=self.config.regeneration_fine_degradation,
                    is_positive=False
                )
                result = self.__get_answer(options.prev_result.question, options)
            case RAGRegenerationStrategies.SHIFT:
                result = self.__regenerate_with_shift(options.prev_result, options.prev_ids)
            case _:
                raise ServiceNotImplementedException(f"Strategy \"{options.strategy}\" is not implemented.") # pyright: ignore[reportUnreachable]
        result.attempt = options.attempt + 1
        return result