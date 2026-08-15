from typing import Optional

from sqlmodel import SQLModel, Field, Relationship

# class BookBase(SQLModel):

class Book(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    title: str = Field(index=True)
    author_id: int | None = Field(default=None, foreign_key="author.id")
    pub_id: int | None = Field(default=None, foreign_key="publisher.id")
    
    author: Optional["Author"] = Relationship(back_populates='books')
    publisher: Optional["Publisher"] = Relationship(back_populates='books')

class AuthorBase(SQLModel):
    name: str = Field(index=True)

class Author(AuthorBase, table=True):
    id: int | None = Field(default=None, primary_key=True)

    books: list["Book"] = Relationship(back_populates='author')

# class PublisherBase:

class Publisher(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(index=True)

    books: list["Book"] = Relationship(back_populates='publisher')


