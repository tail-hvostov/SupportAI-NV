import pytest
from support_ai.dao.history_block.structs import HistoryBlock, HistoryBlockPair

TOPICS : dict[str, list[str]] = {
    "printer_one_quan" : [
        "Плохо печатает принтер.",
        "Возможно, закончилась краска. Проверьте уровень чернил."
    ],
    "sign_in_one_quan" : [
        "Не могу войти в ИИС, хотя логин и пароль правильные.",
        "Воспользуйтесь функцией сброса пароля на странице авторизации."
    ],
    "room_key_one_quan" : [
        "Я не могу найти ключ от аудитории 111-1. На кафедре ключа нет.",
        "Обратитесь за помощью в аудиторию 212-1."
    ]
}

def __make_history_block(topic : list[str], block_id : int) -> HistoryBlock:
    pairs = [HistoryBlockPair(topic[j], topic[j + 1], block_id) for j in range(0, len(topic), 2)]
    block = HistoryBlock(block_id, pairs)
    return block

HISTORY_BLOCKS : dict[str, HistoryBlock] = {}
BLOCK_KEYS : dict[int, str] = {}

for key in TOPICS.keys():
    block = __make_history_block(TOPICS[key], len(HISTORY_BLOCKS))
    HISTORY_BLOCKS[key] = block
    BLOCK_KEYS[block.block_id] = key
BLOCK_KEYS[-1] = "None"

@pytest.mark.parametrize(
    [
        "question",
        "block_keys",
        "expected_choice"
    ],
    [
        (
            "Мне нужно заправить картридж",
            ["printer_one_quan"],
            "printer_one_quan"
        ),
        (
            "Мне нужно заправить картридж",
            ["printer_one_quan", "sign_in_one_quan", "room_key_one_quan"],
            "printer_one_quan"
        ),
        (
            "Как восстановить утерянный студенческий билет?",
            ["printer_one_quan", "sign_in_one_quan", "room_key_one_quan"],
            "None"
        ),
        (
            "Не приходит код подтверждения",
            ["printer_one_quan", "sign_in_one_quan", "room_key_one_quan"],
            "sign_in_one_quan"
        )
    ],
    ids=[
        "Similar topic with 1 quan.",
        "3 one-quan topics where one is similar.",
        "3 one-quan topics where no one is similar.",
        "A blurry question and 3 one-quan topics."
    ]
)
def test_block_choice(history_selector_with_dao, question, block_keys, expected_choice):
    blocks = [HISTORY_BLOCKS[key] for key in block_keys]
    selector = history_selector_with_dao[0]
    block_dao = history_selector_with_dao[1]

    block_dao.get_history_blocks.return_value = blocks
    actual_choice = selector.select_block(0, question)

    if actual_choice is None:
        actual_id = -1
    else:
        actual_id = actual_choice.block_id
    if expected_choice != "None":
        expected_id = HISTORY_BLOCKS[expected_choice].block_id
    else:
        expected_id = -1

    assert expected_id == actual_id, f"Wrong choice. Expected: {BLOCK_KEYS[expected_id]}. Actual: {BLOCK_KEYS[actual_id]}."