# from sqlalchemy import UniqueConstraint
from sqlmodel import Field, SQLModel, UniqueConstraint


class Book(SQLModel, table=True):
    __table_args__ = (UniqueConstraint("title", "author", name="uq_books_title_author"),)

    id: int | None = Field(default=None, primary_key=True)
    title: str = Field(index=True, max_length=500)
    author: str = Field(index=True, max_length=500)