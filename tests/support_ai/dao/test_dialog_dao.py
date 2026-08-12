import pytest
from support_ai.dao.dao_exceptions import DAOObjectNotFoundException
from support_ai.dao.dialog.base_dialog_dao import BaseDialogDAO
from support_ai.dao.dialog.mem_dialog_dao import MemDialogDAO
from support_ai.dao.dialog.structs import DialogStates

test_params = {
    "argnames":     ["dao_type"],
    "argvalues":    [
                        (MemDialogDAO,)
                    ],
    "ids":          [
                        "MemDialogDAO"
                    ]
}

@pytest.mark.parametrize(**test_params)
def test_create_dialog(dao_type):
    instance : BaseDialogDAO = dao_type()

    old_count = instance.get_dialog_count()
    dialog = instance.create_dialog()
    new_count = instance.get_dialog_count()

    assert dialog.state == DialogStates.AWAIT_REQUESTS, f"Wrong dialog initial state. Actual: {dialog.state}. Expected: {DialogStates.AWAIT_REQUESTS}"
    assert 1 == (new_count - old_count), f"Create dialog must create 1 dialog. Actual count: {new_count}. Expected: {old_count + 1}."

@pytest.mark.parametrize(**test_params)
def test_get_dialog(dao_type):
    instance : BaseDialogDAO = dao_type()

    dialog = instance.create_dialog()
    dialog2 = instance.get_dialog(dialog.dialog_id)
    assert dialog == dialog2, "Value from get_dialog must match the original one."

    instance.delete_dialog(dialog.dialog_id)
    with pytest.raises(DAOObjectNotFoundException):
        instance.get_dialog(dialog.dialog_id)

@pytest.mark.parametrize(**test_params)
def test_update_dialog(dao_type):
    instance : BaseDialogDAO = dao_type()

    dialog = instance.create_dialog()
    dialog.state = DialogStates.FINAL_REVIEW
    instance.update_dialog(dialog)
    dialog2 = instance.get_dialog(dialog.dialog_id)
    assert dialog == dialog2, "Value from get_dialog must match the modified one."

    instance.delete_dialog(dialog.dialog_id)
    with pytest.raises(DAOObjectNotFoundException):
        instance.update_dialog(dialog)

@pytest.mark.parametrize(**test_params)
def test_delete_dialog(dao_type):
    instance : BaseDialogDAO = dao_type()
    
    dialog = instance.create_dialog()
    instance.delete_dialog(dialog.dialog_id)
    with pytest.raises(DAOObjectNotFoundException):
        instance.get_dialog(dialog.dialog_id)

@pytest.mark.parametrize(**test_params)
def test_get_dialog_count(dao_type):
    instance : BaseDialogDAO = dao_type()

    count1 = instance.get_dialog_count()
    dialog1 = instance.create_dialog()
    instance.create_dialog()
    count2 = instance.get_dialog_count()
    assert count2 == (2 + count1), f"Wrong dialog count. Actual: {count2}. Expected: {count1 + 2}."

    instance.delete_dialog(dialog1.dialog_id)
    count3 = instance.get_dialog_count()
    assert count3 == (count2 - 1), f"Wrong dialog count. Actual: {count3}. Expected: {count2 - 1}."