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
    TypeDecorator
)
from enum import IntEnum
from pydantic import BaseModel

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

class MySQLDialogMessageOrigins(IntEnum):
    SUPPORT = 0
    USER = 1

class MySQLDialogStates(IntEnum):
    AWAIT_REQUESTS = 0
    REVIEW = 1

class MySQLDialog(SQLAlchemyBase):
    __tablename__ = "dialogs"

    dialog_id : Mapped[int] = mapped_column(primary_key=True)
    state : Mapped[MySQLDialogStates] = mapped_column(IntEnumType(MySQLDialogStates))
    msg_stack : Mapped[int] = mapped_column()

    messages: Mapped[list["MySQLDialogMessage"]] = relationship(
        back_populates="dialog", cascade="all, delete-orphan"
    )
    subanswers: Mapped[list["MySQLDialogSubanswer"]] = relationship(
        back_populates="dialog", cascade="all, delete-orphan"
    )

class MySQLDialogMessage(SQLAlchemyBase):
    __tablename__ = "dialog_messages"

    msg_id : Mapped[int] = mapped_column(primary_key=True)
    dialog_id : Mapped[int] = mapped_column(ForeignKey("dialogs.dialog_id"))
    content : Mapped[str] = mapped_column(Text)
    origin : Mapped[MySQLDialogMessageOrigins] = mapped_column(IntEnumType(MySQLDialogMessageOrigins))

    dialog: Mapped["MySQLDialog"] = relationship(back_populates="messages")

class MySQLDialogSubanswer(SQLAlchemyBase):
    __tablename__ = "dialog_subanswers"

    subans_id : Mapped[int] = mapped_column(primary_key=True)
    dialog_id : Mapped[int] = mapped_column(ForeignKey("dialogs.dialog_id"))
    question : Mapped[str] = mapped_column(Text)
    answer : Mapped[str] = mapped_column(Text)
    quan_ids : Mapped[list[str]] = mapped_column(JSON)

    dialog: Mapped["MySQLDialog"] = relationship(back_populates="subanswers")

class SQLAlchemyConfig(BaseModel):
    user : str
    password : str
    db_name : str
    host : str
    port : int

def create_sqlalchemy_engine(config : SQLAlchemyConfig) -> Engine:
    url = f"mysql+pymysql://{config.user}:{config.password}@{config.host}:{config.port}/{config.db_name}?charset=utf8mb4"
    engine = create_engine(url, echo=True)
    SQLAlchemyBase.metadata.create_all(engine)
    return engine