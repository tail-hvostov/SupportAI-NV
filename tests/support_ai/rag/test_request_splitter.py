import pytest
from support_ai.dao.dialog.structs import DialogMessage, DialogMessageOrigins

def __dialog_msg(content : str, origin : DialogMessageOrigins):
    return DialogMessage(0, 0, content, origin)

@pytest.mark.parametrize(
    [
        "prompt",
        "count",
        "history",
        "clarify_flags"
    ],
    [
        (
            [""],
            0,
            [],
            []
        ),
        (
            ["Привет"],
            0,
            [],
            []
        ),
        (
            ["Добрый день. У меня возникла следующая проблема. Я ввёл логин и пароль от ИИС, но я получил ошибку \"Неверный пароль\", хотя я всё проверил и всё введено правильно."],
            1,
            [],
            [False]
        ),
        (
            [
                "Добрый день. Возникла ещё такая проблема: когда я пытался войти в ИИС, сайт писал, что пароль неверный.",
                "Здравствуйте. Извините, я разобрался. Я сделал опечатку в логине."
            ],
            0,
            [],
            []
        ),
        (
            [
                "Добрый день. Возникла ещё такая проблема: я не могу скачать шаблон заявления для подачи на общежитие в личном кабинете.",
                "Здравствуйте. Спасибо. Я разобрался с той проблемой с интернетом. Я неправильно вводил пароль"
            ],
            1,
            [
                __dialog_msg("Здравствуйте, не получается войти в eduroam. Я использую логин (номер студенческого билета в виде эл. почты) и пароль от ИИС. Помогите!", DialogMessageOrigins.USER),
                __dialog_msg("Добрый день. Проверьте корректность данных, которые вы ввели.", DialogMessageOrigins.SUPPORT)
            ],
            [False]
        ),
        (
            ["""
            Здравствуйте. Меня зовут Иванова Александра Адольфовна. У меня к Вам следующие просьбы:
            1) Когда я прикладываю свой пропуск, турникет обычно не пропускает меня. Не могли бы Вы что-нибудь с этим сделать?
            2) Не могли бы вы сделать выгрузку отчисленных студентов за 2025-2026 года?
            3) У меня тут студент разрабатывает приложение для просмотра расписания БГУИР. Может ли он получить доступ к API личного кабинета, чтобы расширить функциональные возможности приложения?
            """],
            3,
            [],
            [False, False, False]
        ),
        (
            ["""
            Иванова Александра Адольфовна (a.ivanova@bsuir.by).
            Я работала делопроизводителем на кафедре АБВ до 30 июня включительно С 1 июля я перехожу на работу в НИЧ, и для выполнения обязанностей мне необходим доступ в 5-й корпус по пропуску.
            Ранее, при трудоустройстве на кафедру, отдельная карточка сотрудника не оформлялась — доступ был привязан к моей студенческой карте.
            На основании выше прошу:
            1. Продлить действующий доступ по студенческой карте до 25 июля (трудовые отношение в НИЧ с 01.06 по 25.07)
            2. Сохранить рабочую почту a.ivanova@bsuir.by, так как с 30 июля трудоустраиваюсь на кафедру АБВ в качестве инженера по распределению
            """],
            2,
            [],
            [False, False]
        ),
        (
            ["Я подключилась к этой системе, но я вообще тут ничего не понимаю."],
            1,
            [
                __dialog_msg("Здравствуйте. Не могу подключиться к сети eduroam. Ввожу логин (номер студенческого) и пароль от ИИС, но оно не пускает. Что делать?", DialogMessageOrigins.USER),
                __dialog_msg("Здравствуйте. Добавьте к номеру студенческого @bsuir.by.", DialogMessageOrigins.SUPPORT)
            ],
            [True]
        ),
        (
            ["Спасибо. Подключиться к eduroam наконец получилось. Но я так и не разобралась с ЛМС."],
            1,
            [
                __dialog_msg("Логин от eduroam - номер вашего студенческого билета с @bsuir.by, пароль как в ИИС.", DialogMessageOrigins.SUPPORT),
                __dialog_msg("Я не поняла, что значит \"логин - номер вашего студенческого билета с @bsuir.by\"?", DialogMessageOrigins.USER),
                __dialog_msg("Вводите логин в формате XXXXXXXX@bsuir.by, где XXXXXXXX - номер вашего студенческого билета.", DialogMessageOrigins.SUPPORT)
            ],
            [True]
        ),
        (
            ["Здравствуйте. Я пытаюсь восстановить пароль, но код подтверждения не приходит."],
            1,
            [
                __dialog_msg("Здравствуйте. Я не могу войти в СЭО. Я проверил свои учётные данные, и они правильные. Что делать?", DialogMessageOrigins.USER),
                __dialog_msg("Воспользуйтесь функцией сброса пароля.", DialogMessageOrigins.SUPPORT)
            ],
            [False]
        ),
        (
            ["Здравствуйте. А ещё такой вопрос. Где я могу получить ключи от аудитории 111-1? Я спросил на кафедре, но сказали, что ключа нет."],
            1,
            [
                __dialog_msg("Здравствуйте. Я не могу войти в СЭО. Я проверил свои учётные данные, и они правильные. Что делать?", DialogMessageOrigins.USER),
                __dialog_msg("Воспользуйтесь функцией сброса пароля.", DialogMessageOrigins.SUPPORT)
            ],
            [False]
        ),
        (
            ["А можете сделать выгрузку зачисленных студентов за 2024 год?"],
            1,
            [
                __dialog_msg("Проверьте корректность введённых учётных данных. Если всё равно не получится войти, воспользуйтесь функцией восстановления пароля на странице авторизации.", DialogMessageOrigins.SUPPORT)
            ],
            [False]
        )
    ],
    ids=[
        "Empty request",
        "Just hello",
        "Single question",
        "Cancelled question",
        "Fake cancellation",
        "Multiple questions",
        "Long compound request",
        "Direct clarify request",
        "Indirect clarify request",
        "Followup request",
        "Request in history",
        "History starts with support's response"
    ]
)
def test_split_count(request_splitter_with_dao, prompt, count, history, clarify_flags):
    request_splitter = request_splitter_with_dao[0]
    dialog_dao = request_splitter_with_dao[1]
    dialog_dao.get_last_messages.return_value = history
    split_result = request_splitter.split_request(0, prompt)
    assert len(split_result) == count, f"Invalid split result length. Actual: {len(split_result)}. Expected: {count}."
    actual_clarify_flags = [i.clarify for i in split_result]
    for (actual, expected) in zip(actual_clarify_flags, clarify_flags):
        assert actual == expected, f"Invalid clarify flags. Actual: {actual_clarify_flags}. Expected: {clarify_flags}."