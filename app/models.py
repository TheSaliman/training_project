from typing import Optional

from sqlmodel import Field, SQLModel, UniqueConstraint, Column, ForeignKey, Text
from pgvector.sqlalchemy import Vector


class Book(SQLModel, table=True):
    __tablename__ = "books"
    __table_args__ = (UniqueConstraint("title", "author", name="uq_books"),)

    id: int | None = Field(default=None, primary_key=True)
    title: str = Field(index=True, max_length=500)
    author: Optional[str] = Field(index=True, max_length=500)


class Edition(SQLModel, table=True):
    __tablename__ = "editions"
    __table_args__ = (UniqueConstraint("book_id", "publisher", name="uq_editions"),)

    id: int | None = Field(default=None, primary_key=True)
    book_id: int = Field(
        sa_column=Column(
            ForeignKey("books.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        )
    )
    publisher: Optional[str] = Field(index=True, max_length=500)
    translator: Optional[str] = Field(index=True, max_length=500)
    year: Optional[int] = None
    pages: Optional[int] = None
    shabak: Optional[str] = None
    cover_url: Optional[str] = None
    description: Optional[str] = Field(default=None, sa_column=Column(Text))
    source_url: Optional[str] = None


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


class EditionOut(SQLModel):
    id: int
    publisher: Optional[str] = None
    translator: Optional[str] = None
    year: Optional[int] = None
    pages: Optional[int] = None
    shabak: Optional[str] = None
    cover_url: Optional[str] = None
    description: Optional[str] = None
    source_url: Optional[str] = None


class BookOut(SQLModel):
    id: int
    title: str
    author: Optional[str] = None
    editions: list[EditionOut] = []
