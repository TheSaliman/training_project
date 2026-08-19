from typing import Optional

from sqlmodel import Field, SQLModel, UniqueConstraint, Column, ForeignKey, Text
from pgvector.sqlalchemy import Vector


class Book(SQLModel, table=True):
    __tablename__ = "books"
    __table_args__ = (UniqueConstraint("title", "author", "publisher", name="uq_books"),)

    id: int | None = Field(default=None, primary_key=True)
    title: str = Field(index=True, max_length=500)
    author: Optional[str] = Field(index=True, max_length=500)
    publisher: Optional[str] = Field(index=True, max_length=500)


class BookEmbedding(SQLModel, table=True):
    __tablename__ = "book_embeddings"

    id: Optional[int] = Field(default=None, primary_key=True)

    book_id: int = Field(
        sa_column=Column(
            ForeignKey("books.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        )
    )

    searchable_text: str = Field(
        sa_column=Column(Text, nullable=False)
    )

    embedding: list[float] = Field(
        sa_column=Column(Vector(4096), nullable=False)
    )