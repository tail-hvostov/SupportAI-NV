from flask import Blueprint, request, jsonify
from threading import Lock
from support_ai.rag.dtos import RAGAskOptions, RAGPushMessagesOptions, RAGQueryDialogOptions, RAGRegenerateOptions, RAGReviewOptions
from support_ai.web.routes.schemas import (
    AskBody,
    AskResponse,
    AddQuansBody,
    GetDialogQuery,
    GetDialogsResponse,
    GitlabBody,
    PushMessagesBody,
    GetDialogResponse,
    RegenerateBody,
    RegenerateResponse,
    ReviewBody,
    ReviewResponse,
    SystemPromptBody,
    UpdateQuansBody,
    UpdateQuanBody,
    ParseAttachmentForm,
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

@api_bp.route('/v2/dialogs', methods=['GET'])
@api.validate(
    resp=Response(HTTP_200=GetDialogsResponse)
)
def get_dialogs():
    """
    Возвращает список существующих диалогов.
    """
    with lock:
        ids = rag.get_dialogs()
    return ids, 200

@api_bp.route("/v2/dialogs", methods=['PUT'])
@api.validate(
    json=AskBody,
    resp=Response(HTTP_200=AskResponse, HTTP_404=ErrorResponse, HTTP_409=ErrorResponse)
)
def ask_in_new_dialog(json : AskBody):
    """
    Метод для отправки последних сообщений пользователя с целью формирования прототипа ответа. Работает в новом диалоге.
    """
    options = RAGAskOptions(None, json.incoming_requests)
    with lock:
        res = rag.ask(options)
    response = AskResponse(**__dump_dataclass(res))
    return jsonify(response.model_dump()), 200

@api_bp.route("/v2/dialogs/<int:dialog_id>", methods=['GET'])
@api.validate(
    query=GetDialogQuery,
    resp=Response(HTTP_200=GetDialogResponse, HTTP_404=ErrorResponse)
)
def get_dialog(dialog_id : int, query : GetDialogQuery):
    """
    Метод для проверки состояния диалога в системе.
    """
    options = RAGQueryDialogOptions(dialog_id, query.include_messages, query.message_count, query.include_subanswers)
    with lock:
        res = rag.query_dialog(options)
    response = GetDialogResponse(**__dump_dataclass(res))
    return jsonify(response.model_dump()), 200

@api_bp.route("/v2/dialogs/<int:dialog_id>/ask", methods=['POST'])
@api.validate(
    json=AskBody,
    resp=Response(HTTP_200=AskResponse, HTTP_404=ErrorResponse, HTTP_409=ErrorResponse)
)
def ask(dialog_id : int, json : AskBody):
    """
    Метод для отправки последних сообщений пользователя с целью формирования прототипа ответа.
    """
    options = RAGAskOptions(dialog_id, json.incoming_requests)
    with lock:
        res = rag.ask(options)
    response = AskResponse(**__dump_dataclass(res))
    return jsonify(response.model_dump()), 200

@api_bp.route("/v2/dialogs/<int:dialog_id>/review", methods=['POST'])
@api.validate(
    json=ReviewBody,
    resp=Response(HTTP_200=ReviewResponse, HTTP_404=ErrorResponse, HTTP_409=ErrorResponse)
)
def review(dialog_id : int, json : ReviewBody):
    """
    Метод для оценки и редактирования прототипа ответа.
    """
    options = RAGReviewOptions(dialog_id, json.split_complete, json.content)
    with lock:
        res = rag.review(options)
    response = ReviewResponse(**__dump_dataclass(res))
    return jsonify(response.model_dump()), 200

@api_bp.route("/v2/dialogs/<int:dialog_id>/reset", methods=['POST'])
@api.validate(
    resp=Response(HTTP_204=None, HTTP_404=ErrorResponse)
)
def reset_dialog(dialog_id : int):
    """
    Метод для сброса диалога в состояние ожидания новых запросов.
    """
    with lock:
        rag.reset_dialog(dialog_id)
    return "", 204

@api_bp.route("/v2/dialogs/<int:dialog_id>/push_messages", methods=['POST'])
@api.validate(
    json=PushMessagesBody,
    resp=Response(HTTP_204=None, HTTP_404=ErrorResponse, HTTP_409=ErrorResponse)
)
def push_messages(dialog_id : int, json : PushMessagesBody):
    """
    Метод "проталкивания" сообщений в конец диалога. Для успешного выполнения диалог должен ожидать новых запросов.
    """
    options = RAGPushMessagesOptions(dialog_id, json.messages)
    with lock:
        rag.push_messages(options)
    return "", 204

@api_bp.route("/v2/dialogs/<int:dialog_id>", methods=['DELETE'])
@api.validate(
    resp=Response(HTTP_204=None)
)
def delete_dialog(dialog_id : int):
    """
    Удаляет диалог по его id.
    """
    with lock:
        rag.delete_dialog(dialog_id)
    return "", 204

@api_bp.route("/v2/subanswers/<int:subans_id>/regenerate", methods=['POST'])
@api.validate(
    json=RegenerateBody,
    resp=Response(HTTP_200=RegenerateResponse, HTTP_404=ErrorResponse)
)
def regenerate(subans_id : int, json : RegenerateBody):
    """
    Отдаёт новый ответ на вопрос.
    В зависимости от стратегии некоторые вопросы-ответы могут быть оштрафованы.
    """
    options = RAGRegenerateOptions(subans_id, json.correct_question, json.strategy)
    with lock:
        res = rag.regenerate(options)
    response = RegenerateResponse(**__dump_dataclass(res))
    return jsonify(response.model_dump()), 200

@api_bp.route('/v2/quans', methods=['PUT'])
@api.validate(
    json=AddQuansBody,
    resp=Response(HTTP_204=None),
    tags=["quan-importing"]
)
def add_quans(json : AddQuansBody):
    """
    Вызов добавления вопрос-ответов в Qdrant.
    """
    with lock:
        rag.add_answers(json.questions, json.answers)
    return "", 204

@api_bp.route('/v2/quans/import_from_gitlab', methods=['PUT'])
@api.validate(
    json=GitlabBody,
    resp=Response(HTTP_204=None, HTTP_424=ErrorResponse),
    tags=["quan-importing"]
)
def parse_gitlab(json : GitlabBody):
    """
    Вызов парсинга базы данных с gitlab.
    Возвращает json при успешном добавлении или ошибку при неудаче.
    Неплохая эффективность достигалась без включения конфиденциальных сообщений.
    """
    with lock:
        rag.parse_remote_gitlab(json.url, json.token, json)
    return "", 204

@api_bp.route('/v2/quans/import_from_file', methods=['PUT'])
@api.validate(
    form=ParseAttachmentForm,
    resp=Response(HTTP_204=None, HTTP_424=ErrorResponse),
    tags=["quan-importing"]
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
    
    return "", 204

@api_bp.route('/v2/quans/update_single', methods=['PATCH'])
@api.validate(
    json=UpdateQuanBody,
    resp=Response(HTTP_204=None, HTTP_404=ErrorResponse),
    tags=["quan-updating", "useless"]
)
def update_qa(json : UpdateQuanBody):
    """
    Вызов метода по смене существующего ответа на вопрос на новый ответ. Это дополнение к методу update_quastions_answers().
    Данный метод реализует смену конкретного ответа на вопрос.

    Метод достаточно бесполезный и оставлен для обратной совместимости с проектом предшественника.
    """
    with lock:
        rag.update_quan(json.question, json.answer)
    return "", 204

@api_bp.route('/v2/quans', methods=['PATCH'])
@api.validate(
    json=UpdateQuansBody,
    resp=Response(HTTP_204=None),
    tags=["quan-updating", "useless"]
)
def update_questions_answers(json : UpdateQuansBody):
    """
    Вызов метода по смене существующих ответов на вопросы на новые (определенная тематика).
    Пример: у нас есть 100 схожих опросов по оплате ведомости, ответы связаны с оплатой через ЕРИП.
    Мы поменяли оплату и теперь платим через ОПЛАТИ, старые ответы на вопросы надо поменять.
    !!! Все 100 вопросов не получится поменять, можно только часть, а остальное только вручную.
    Ответы не тупо заменяются, а прогоняются через нейронку.

    Метод достаточно бесполезный и оставлен для обратной совместимости с проектом предшественника.
    """
    with lock:
        rag.update_quan_group(json.question, json.answer, json.num_questions)
    return "", 204

@api_bp.route('/v2/quans', methods=['DELETE'])
@api.validate(
    resp=Response(HTTP_204=None)
)
def wipe_quans():
    """
    Метод вызова очистки Qdrant.
    """
    with lock:
        rag.wipe()
    return "", 204

@api_bp.route('/v2/system_prompt', methods=['PATCH'])
@api.validate(
    json=SystemPromptBody,
    resp=Response(HTTP_204=None)
)
def system_prompt(json : SystemPromptBody):
    """
    Вызов метода по смене системного промпта.
    """
    with lock:
        rag.change_system_prompt(json.message)
    return "", 204