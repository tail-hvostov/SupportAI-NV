from flask import Blueprint, request, jsonify, render_template
from threading import Lock
from support_ai.web.schemas import (
    AskBody,
    AskResponse,
    ChatBody,
    AddBody,
    GitlabBody,
    PushMessagesBody,
    QueryDialogBody,
    QueryDialogResponse,
    ResetDialogBody,
    ReviewBody,
    ReviewResponse,
    SysPromptBody,
    UpdateQuansBody,
    UpdateQuanBody,
    ApproveAnswerBody,
    RegenerateAnswerBody,
    MistakeReportBody,
    ParseAttachmentForm,
    ChatResponse,
    ErrorResponse
)
from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename
import os
from support_ai.web.constants import UPLOADS_FOLDER
from pathlib import Path
from spectree import Response, SpecTree
import support_ai.web.service_provider
from pydantic import TypeAdapter

rag = support_ai.web.service_provider.init_rag()
api_bp = Blueprint('api', __name__)
#Реализацию потокобезопасности завещаю следующему практиканту
lock = Lock()

api = SpecTree("flask", title="SupportAI API", version="2.0")

def __dump_dataclass(obj : object) -> dict:
    return TypeAdapter(type(obj)).dump_python(obj)

@api_bp.route('/')
def index():
    """
    Метод вызова html файла (сайта).
    """
    return render_template('index.html')

@api_bp.route('/chat', methods=['POST'])
@api.validate(
    json=ChatBody,
    resp=Response(HTTP_200=ChatResponse)
)
def chat(json : ChatBody):
    """
    Вызов чата, отправка сообщения от пользователя к системе.
    Возвращает json при успешном добавлении или ошибку при неудаче
    """
    raw_data = request.get_data(as_text=True)
    print(f"Incoming request: {raw_data}")
    with lock:
        res = rag.get_answer(json.question, json)
    response = ChatResponse(**res.model_dump())
    return jsonify(response.model_dump()), 200

@api_bp.route('/ask', methods=['POST'])
@api.validate(
    json=AskBody,
    resp=Response(HTTP_200=AskResponse, HTTP_404=ErrorResponse, HTTP_409=ErrorResponse)
)
def ask(json : AskBody):
    """
    Метод для отправки последних сообщений пользователя с целью формирования прототипа ответа.
    """
    with lock:
        res = rag.ask(json)
    response = AskResponse(**__dump_dataclass(res))
    return jsonify(response.model_dump()), 200

@api_bp.route('/review', methods=['POST'])
@api.validate(
    json=ReviewBody,
    resp=Response(HTTP_200=ReviewResponse, HTTP_404=ErrorResponse, HTTP_409=ErrorResponse)
)
def review(json : ReviewBody):
    """
    Метод для оценки и редактирования прототипа ответа.
    """
    with lock:
        res = rag.review(json)
    response = ReviewResponse(**__dump_dataclass(res))
    return jsonify(response.model_dump()), 200

@api_bp.route('/query_dialog', methods=['GET'])
@api.validate(
    json=QueryDialogBody,
    resp=Response(HTTP_200=QueryDialogResponse, HTTP_404=ErrorResponse)
)
def query_dialog(json : QueryDialogBody):
    """
    Метод для проверки состояния диалога в системе.
    """
    with lock:
        res = rag.query_dialog(json)
    response = ReviewResponse(**__dump_dataclass(res))
    return jsonify(response.model_dump()), 200

@api_bp.route('/push_messages', methods=['POST'])
@api.validate(
    json=PushMessagesBody,
    resp=Response(HTTP_204=None, HTTP_404=ErrorResponse, HTTP_409=ErrorResponse)
)
def push_messages(json : PushMessagesBody):
    """
    Метод "проталкивания" сообщений в конец диалога. Для успешного выполнения диалог должен ожидать новых запросов.
    """
    with lock:
        rag.push_messages(json)
    return "", 204

@api_bp.route('/reset_dialog', methods=['POST'])
@api.validate(
    json=ResetDialogBody,
    resp=Response(HTTP_204=None, HTTP_404=ErrorResponse)
)
def reset_dialog(json : ResetDialogBody):
    """
    Метод для сброса диалога в состояние ожидания новых запросов.
    """
    with lock:
        rag.reset_dialog(json.dialog_id)
    return "", 204

@api_bp.route('/add', methods=['POST'])
@api.validate(
    json=AddBody,
    resp=Response(HTTP_201=None)
)
def add(json : AddBody):
    """
    Вызов добавления вопрос-ответов в Qdrant.
    Возвращает json при успешном добавлении или ошибку при неудаче
    """
    with lock:
        rag.add_answers(json.questions, json.answers)
    return "", 201

@api_bp.route('/parse_gitlab', methods=['POST'])
@api.validate(
    json=GitlabBody,
    resp=Response(HTTP_201=None, HTTP_424=ErrorResponse)
)
def parse_gitlab(json : GitlabBody):
    """
    Вызов парсинга базы данных с gitlab.
    Возвращает json при успешном добавлении или ошибку при неудаче.
    Неплохая эффективность достигалась без включения конфиденциальных сообщений.
    """
    with lock:
        rag.parse_remote_gitlab(json.url, json.token, json)
    return "", 201

@api_bp.route('/sys_prompt', methods=['POST'])
@api.validate(
    json=SysPromptBody,
    resp=Response(HTTP_204=None)
)
def sys_prompt(json : SysPromptBody):
    """
    Вызов метода по смене системного промпта.
    Возвращает json при успешном изменении или ошибку при неудаче
    """
    with lock:
        rag.change_sys_prompt(json.message)
    return "", 204

@api_bp.route('/wipe', methods=['DELETE'])
@api.validate(
    resp=Response(HTTP_204=None)
)
def wipe():
    """
    Метод вызова очистки Qdrant.
    Возвращает json при успешном удалении.
    """
    with lock:
        rag.wipe()
    return "", 204

@api_bp.route('/update_questions_answers', methods=['PUT'])
@api.validate(
    json=UpdateQuansBody,
    resp=Response(HTTP_204=None)
)
def update_questions_answers(json : UpdateQuansBody):
    """
    Вызов метода по смене существующих ответов на вопросы на новые (определенная тематика).
    Пример: у нас есть 100 схожих опросов по оплате ведомости, ответы связаны с оплатой через ЕРИП.
    Мы поменяли оплату и теперь платим через ОПЛАТИ, старые ответы на вопросы надо поменять.
    !!! все 100 вопросов не получится поменять, можно только часть, а остальное только вручную.
    Ответы не тупо заменяются, а прогоняются через нейронку.

    Возвращает json при успешном обновлении или ошибку при неудаче
    """
    with lock:
        rag.update_quan_group(json.question, json.answer, json.num_questions)
    return "", 204
    
@api_bp.route('/update_qa', methods=['PUT'])
@api.validate(
    json=UpdateQuanBody,
    resp=Response(HTTP_204=None, HTTP_404=ErrorResponse)
)
def update_qa(json : UpdateQuanBody):
    """
    Вызов метода по смене существующего ответа на вопрос на новый ответ. Это дополнение к методу update_quastions_answers().
    Данный метод реализует смену конкретного ответа на вопрос.

    Возвращает json при успешном обновлении или ошибку при неудаче
    """
    with lock:
        rag.update_quan(json.question, json.answer)
    return "", 204

@api_bp.route('/approve_answer', methods=['POST'])
@api.validate(
    json=ApproveAnswerBody,
    resp=Response(HTTP_204=None)
)
def approve_answer(json : ApproveAnswerBody):
    """
    Повышает рейтинг для вопросов-ответов с указанным id.
    """
    with lock:
        rag.approve_answer(json.ids)
    return "", 204

@api_bp.route('/regenerate_answer', methods=['POST'])
@api.validate(
    json=RegenerateAnswerBody,
    resp=Response(HTTP_200=ChatResponse)
)
def regenerate_answer(json : RegenerateAnswerBody):
    """
    Отдаёт новый ответ на вопрос.
    В зависимости от стратегии указанные вопросы-ответы могут быть оштрафованы.
    """
    with lock:
        res = rag.regenerate_answer(json)
    response = ChatResponse(**res.model_dump())
    return jsonify(response.model_dump()), 200

@api_bp.route('/mistake_report', methods=['POST'])
@api.validate(
    json=MistakeReportBody,
    resp=Response(HTTP_204=None)
)
def mistake_report(json : MistakeReportBody):
    """
    Понижает рейтинг для указанных вопросов-ответов и записывает новый правильный вопрос-ответ.
    """
    with lock:
        rag.mistake_report(json.correct_result, json.ids)
    return "", 204

@api_bp.route('/parse_attachment', methods=['PUT'])
@api.validate(
    form=ParseAttachmentForm,
    resp=Response(HTTP_201=None, HTTP_424=ErrorResponse)
)
def parse_attachment(form : ParseAttachmentForm):
    """
    Заполнение БД с помощью файла с выгрузкой Gitlab.
    Неплохая эффективность достигалась без включения конфиденциальных сообщений.
    """
    if 'file' not in request.files:
        return jsonify({"error": "No file part in the request"}), 400
    file: FileStorage = request.files['file']
    
    if not file.filename:
        return jsonify({"error": "No file selected"}), 400

    filename = secure_filename(file.filename)
    filename = os.path.join(UPLOADS_FOLDER, filename)

    try:
        file.save(filename)
        with lock:
            rag.parse_gitlab_from_file(filename, form)
    finally:
        Path(filename).unlink(missing_ok=True)
    
    return "", 201