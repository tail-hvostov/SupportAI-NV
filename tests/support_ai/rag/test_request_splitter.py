import pytest
from support_ai.dao.dialog.structs import DialogMessage, DialogMessageOrigin

@pytest.mark.parametrize(
    [
        "prompt",
        "count",
        "history"
    ],
    [
        (
            "",
            0,
            []
        ),
        (
            "Привет",
            0,
            []
        ),
        (
            "Добрый день. У меня возникла следующая проблема. Я ввёл логин и пароль от ИИС, но я получил ошибку \"Неверный пароль\", хотя я всё проверил и всё введено правильно.",
            1,
            []
        ),
        (
            """
            Добрый день. Возникла ещё такая проблема: когда я пытался войти в ИИС, сайт писал, что пароль неверный.
            Здравствуйте. Извините, я разобрался. Я сделал опечатку в логине.
            """,
            0,
            []
        ),
        (
            """
            Добрый день. Возникла ещё такая проблема: когда я пытался войти в ИИС, сайт писал, что пароль неверный.
            Здравствуйте. Я разобрался с той проблемой с интернетом. Я неправильно вводил логин
            """,
            0,
            [
                DialogMessage("Здравствуйте, не получается войти в eduroam. Я использую логин (номер студенческого билета) и пароль от ИИС. Помогите!", DialogMessageOrigin.USER)
            ]
        )
    ],
    ids=[
        "Empty request",
        "Just hello",
        "Single question",
        "Cancelled question",
        "Fake cancellation"
    ]
)
def test_split_count(request_splitter_with_dao, prompt, count, history):
    request_splitter = request_splitter_with_dao[0]
    dialog_dao = request_splitter_with_dao[1]
    dialog_dao.get_messages.return_value = history
    split_result = request_splitter.split_request(prompt)
    assert len(split_result) == count, f"Invalid split result length. Actual: {len(split_result)}. Expected: {count}."