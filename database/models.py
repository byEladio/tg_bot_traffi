from typing import List

from sqlalchemy import BigInteger, String, Numeric,ForeignKey
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.ext.asyncio import AsyncAttrs, create_async_engine, async_sessionmaker

engine = create_async_engine(url="sqlite+aiosqlite:///database.sqlite3")

async_session = async_sessionmaker(engine)

class Base(AsyncAttrs,DeclarativeBase):
    ...

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    chat_id: Mapped[int] = mapped_column(BigInteger)
    username: Mapped[str] = mapped_column(String(40),nullable=True)
    balance: Mapped[float] = mapped_column(Numeric(precision=10, scale=2), default=0.00)
    registration: Mapped[str] = mapped_column(String(225))
    phone: Mapped[str] = mapped_column(String(20), nullable=True)
    group_id: Mapped[int] = mapped_column(ForeignKey("groups.group_id"),default=None,nullable=True)
    language: Mapped[str] = mapped_column(String(20),nullable=True)

    group: Mapped["Group"] = relationship(back_populates="users")


class Group(Base):
    __tablename__ = "groups"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(20))
    group_id: Mapped[int] = mapped_column(unique=True)
    chat_id: Mapped[int] = mapped_column(BigInteger)
    link: Mapped[str] = mapped_column()

    users: Mapped[List["User"]] = relationship(back_populates="group")



class Task(Base):
    __tablename__ = "tasks"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    type: Mapped[str] = mapped_column()
    title: Mapped[str] = mapped_column()
    description: Mapped[str] = mapped_column()
    reward: Mapped[float] = mapped_column()
    channel_id: Mapped[int] = mapped_column(nullable=True)
    channel_url: Mapped[str] = mapped_column(nullable=True)
    registration_url: Mapped[str] = mapped_column(nullable=True)
    registration_id: Mapped[int] = mapped_column(nullable=True)
    position: Mapped[int] = mapped_column()
    group_id: Mapped[int] = mapped_column(ForeignKey("groups.group_id"))
    active: Mapped[int] = mapped_column()


class Completed_tasks(Base):
    __tablename__ = "completed_tasks"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    chat_id: Mapped[int] = mapped_column(BigInteger)
    task_id: Mapped[int] = mapped_column()


class Setting(Base):
    __tablename__ = "settings"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column()
    value: Mapped[str] = mapped_column()


class Withdrawal(Base):
    __tablename__ = "withdrawals"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    chat_id: Mapped[int] = mapped_column(BigInteger)
    card: Mapped[int] = mapped_column(BigInteger)
    amount: Mapped[int] = mapped_column(Numeric(precision=10, scale=2))
    status: Mapped[str] = mapped_column()
    create: Mapped[str] = mapped_column()


async def async_main():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)










