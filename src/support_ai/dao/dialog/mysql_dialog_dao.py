import dataclasses

from support_ai.dao.dao_exceptions import DAOObjectNotFoundException
from support_ai.dao.dialog.base_dialog_dao import BaseDialogDAO
from support_ai.dao.dialog.structs import (
    Dialog,
    DialogMessage,
    DialogSubanswer
)
from sqlalchemy import (
    Engine,
    select,
    func,
    insert,
    delete
)
from sqlalchemy.orm import (
    Session,
    aliased
)
from support_ai.dao.sqlalchemy import MySQLDialog, MySQLDialogMessage, MySQLDialogSubanswer

class MySQLDialogDAO(BaseDialogDAO):
    """
    DAO для диалогов, использующая MySQL.
    """

    engine : Engine

    @staticmethod
    def __convert_dialog_to_outer(inner : MySQLDialog) -> Dialog:
        return Dialog(inner.dialog_id, inner.state, inner.msg_stack)

    @staticmethod
    def __convert_message_to_outer(inner : MySQLDialogMessage) -> DialogMessage:
        return DialogMessage(inner.msg_id, inner.dialog_id, inner.content, inner.origin)

    @staticmethod
    def __convert_subanswer_to_outer(inner : MySQLDialogSubanswer) -> DialogSubanswer:
        return DialogSubanswer(inner.subans_id, inner.dialog_id, inner.question, inner.answer, inner.quan_ids)

    def __init__(self, engine : Engine):
        self.engine = engine

    def create_dialog(self, dialog : Dialog) -> Dialog:
        with Session(self.engine) as session:
            params = dataclasses.asdict(dialog)
            params.pop("dialog_id")
            inner = MySQLDialog(**params)
            session.add(inner)
            # MySQL не поддерживает INSERT ... RETURNING, поэтому id
            # генерируется на стороне БД и подтягивается после flush.
            session.flush()
            result = MySQLDialogDAO.__convert_dialog_to_outer(inner)
            session.commit()
            return result

    def get_dialog_count(self) -> int:
        with Session(self.engine) as session:
            cnt = select(func.count()).select_from(MySQLDialog)
            return session.execute(cnt).scalar_one()

    def get_dialog(self, dialog_id : int) -> Dialog:
        with Session(self.engine) as session:
            dialog = session.scalar(select(MySQLDialog).where(MySQLDialog.dialog_id == dialog_id))
            if dialog:
                return MySQLDialogDAO.__convert_dialog_to_outer(dialog)
            else:
                raise DAOObjectNotFoundException(f"There is not a dialog with id={dialog_id}")

    def delete_dialog(self, dialog_id : int):
        with Session(self.engine) as session:
            dialog = session.scalar(select(MySQLDialog).where(MySQLDialog.dialog_id == dialog_id))
            if dialog:
                session.delete(dialog)
                session.commit()
            else:
                raise DAOObjectNotFoundException(f"There is not a dialog with id={dialog_id}")

    def update_dialog(self, dialog : Dialog):
        with Session(self.engine) as session:
            fetched_dialog = session.scalar(select(MySQLDialog).where(MySQLDialog.dialog_id == dialog.dialog_id))
            if fetched_dialog:
                fetched_dialog.state = dialog.state
                fetched_dialog.msg_stack = dialog.msg_stack
                session.commit()
            else:
                raise DAOObjectNotFoundException(f"There is not a dialog with id={dialog.dialog_id}")

    def get_last_messages(self, dialog_id : int, count : int | None = None) -> list[DialogMessage]:
        with Session(self.engine) as session:
            request = select(MySQLDialogMessage).where(MySQLDialogMessage.dialog_id == dialog_id)
            if count:
                request = request.order_by(MySQLDialogMessage.msg_id.desc()).limit(count).subquery()
                request = select(aliased(MySQLDialogMessage, request)).order_by(request.c.msg_id)
            else:
                request = request.order_by(MySQLDialogMessage.msg_id)
            messages = session.scalars(request)
            return [MySQLDialogDAO.__convert_message_to_outer(i) for i in messages]

    def add_messages(self, dialog_id : int, messages : list[DialogMessage]):
        with Session(self.engine) as session:
            dialog = session.scalar(select(MySQLDialog).where(MySQLDialog.dialog_id == dialog_id))
            if dialog:
                params = [dataclasses.asdict(i) for i in messages]
                for item in params:
                    item.pop("msg_id")
                ins = insert(MySQLDialogMessage).values(params)
                session.execute(ins)
                session.commit()
            else:
                raise DAOObjectNotFoundException(f"There is not a dialog with id={dialog_id}")

    def pop_messages(self, dialog_id : int, count : int):
        with Session(self.engine) as session:
            popped = select(MySQLDialogMessage.msg_id).where(MySQLDialogMessage.dialog_id == dialog_id).order_by(MySQLDialogMessage.msg_id.desc()).limit(count).subquery()
            start_id = select(popped).order_by(popped.c.msg_id).limit(1).scalar_subquery()
            request = delete(MySQLDialogMessage).where((MySQLDialogMessage.dialog_id == dialog_id), (MySQLDialogMessage.msg_id >= start_id))
            session.execute(request)
            session.commit()

    def get_subanswers(self, dialog_id : int) -> list[DialogSubanswer]:
        with Session(self.engine) as session:
            request = select(MySQLDialogSubanswer).where(MySQLDialogSubanswer.dialog_id == dialog_id)
            subanswers = session.scalars(request)
            return [MySQLDialogDAO.__convert_subanswer_to_outer(i) for i in subanswers]

    def set_subanswers(self, dialog_id : int, subanswers : list[DialogSubanswer]):
        with Session(self.engine) as session:
            params = [dataclasses.asdict(i) for i in subanswers]
            for item in params:
                item.pop("subans_id")
            dialog = session.get(MySQLDialog, dialog_id)
            if not dialog:
                raise DAOObjectNotFoundException(f"There is not a dialog with id={dialog_id}")
            dialog.subanswers = [MySQLDialogSubanswer(**fields) for fields in params]
            session.commit()

    def get_subanswer(self, subans_id : int) -> DialogSubanswer:
        with Session(self.engine) as session:
            subanswer = session.scalar(select(MySQLDialogSubanswer).where(MySQLDialogSubanswer.subans_id == subans_id))
            if subanswer:
                return MySQLDialogDAO.__convert_subanswer_to_outer(subanswer)
            else:
                raise DAOObjectNotFoundException(f"There is not a subanswer with id={subans_id}")

    def update_subanswer(self, subans : DialogSubanswer):
        with Session(self.engine) as session:
            subanswer = session.scalar(select(MySQLDialogSubanswer).where(MySQLDialogSubanswer.subans_id == subans.subans_id))
            if subanswer:
                subanswer.quan_ids = subans.quan_ids
                subanswer.answer = subans.answer
                subanswer.question = subans.question
                session.commit()
            else:
                raise DAOObjectNotFoundException(f"There is not a subanswer with id={subans.subans_id}")

    def get_dialogs(self) -> list[Dialog]:
        with Session(self.engine) as session:
            request = select(MySQLDialog)
            result = session.scalars(request).all()
            return [MySQLDialogDAO.__convert_dialog_to_outer(i) for i in result]