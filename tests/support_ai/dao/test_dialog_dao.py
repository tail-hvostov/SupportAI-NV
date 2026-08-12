import pytest
from support_ai.dao.dialog.base_dialog_dao import BaseDialogDAO
from support_ai.dao.dialog.mem_dialog_dao import MemDialogDAO

@pytest.mark.parametrize(
    ["dao_type"],
    [
        (MemDialogDAO,)
    ],
    ids=[
        "MemDialogDAO"
    ]
)
def test_create_dialog(dao_type):
    instance : BaseDialogDAO = dao_type()

    old_count = instance.get_dialog_count()
    instance.create_dialog()
    new_count = instance.get_dialog_count()
    assert 1 == (new_count - old_count), f"Create dialog must create 1 dialog. Actual count: {new_count}. Expected: {old_count + 1}."