from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    relationship
)
from sqlalchemy import (
    create_engine,
    ForeignKey,
    Text,
    JSON,
    Engine,
    Integer,
    TypeDecorator,
    event
)
import sqlite3
from enum import IntEnum
from pydantic import BaseModel
from support_ai.dao.dialog.structs import (
    DialogMessageOrigins,
    DialogStates
)

class SQLAlchemyBase(DeclarativeBase):
    pass

class IntEnumType(TypeDecorator):
    impl = Integer
    cache_ok = True

    def __init__(self, enum_class, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._enum_class = enum_class

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        return value.value if isinstance(value, IntEnum) else int(value)

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        return self._enum_class(value)

class MySQLDialog(SQLAlchemyBase):
    __tablename__ = "dialogs"

    dialog_id : Mapped[int] = mapped_column(primary_key=True)
    state : Mapped[DialogStates] = mapped_column(IntEnumType(DialogStates))
    msg_stack : Mapped[int] = mapped_column()

    messages: Mapped[list["MySQLDialogMessage"]] = relationship(
        back_populates="dialog", cascade="all, delete-orphan", passive_deletes=True
    )
    subanswers: Mapped[list["MySQLDialogSubanswer"]] = relationship(
        back_populates="dialog", cascade="all, delete-orphan", passive_deletes=True
    )

class MySQLDialogMessage(SQLAlchemyBase):
    __tablename__ = "dialog_messages"

    msg_id : Mapped[int] = mapped_column(primary_key=True)
    dialog_id : Mapped[int] = mapped_column(ForeignKey("dialogs.dialog_id", ondelete="CASCADE"))
    content : Mapped[str] = mapped_column(Text)
    origin : Mapped[DialogMessageOrigins] = mapped_column(IntEnumType(DialogMessageOrigins))

    dialog: Mapped["MySQLDialog"] = relationship(back_populates="messages")

class MySQLDialogSubanswer(SQLAlchemyBase):
    __tablename__ = "dialog_subanswers"

    subans_id : Mapped[int] = mapped_column(primary_key=True)
    dialog_id : Mapped[int] = mapped_column(ForeignKey("dialogs.dialog_id", ondelete="CASCADE"))
    question : Mapped[str] = mapped_column(Text)
    answer : Mapped[str] = mapped_column(Text)
    quan_ids : Mapped[list[str]] = mapped_column(JSON)

    dialog: Mapped["MySQLDialog"] = relationship(back_populates="subanswers")

class SQLAlchemyConfig(BaseModel):
    user : str
    password : str
    db_name : str
    host : str = "localhost"
    port : int = 3306
    in_memory : bool = False
    verbose : bool = False

@event.listens_for(Engine, "connect")
def _sqlite_fk_on(dbapi_conn, rec):
    if isinstance(dbapi_conn, sqlite3.Connection):  # только для sqlite
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

def create_sqlalchemy_engine(config : SQLAlchemyConfig) -> Engine:
    if config.in_memory:
        url = "sqlite:///:memory:"
    else:
        url = f"mysql+pymysql://{config.user}:{config.password}@{config.host}:{config.port}/{config.db_name}?charset=utf8mb4"
    engine = create_engine(url, echo=config.verbose)
    if config.in_memory:
        event.listen(engine, "connect", _sqlite_fk_on)
    SQLAlchemyBase.metadata.create_all(engine)
    return engine