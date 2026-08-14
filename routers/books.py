from fastapi import APIRouter, HTTPException
from sqlmodel import select

from training_project.models import Book
from training_project.database import SessionDep

router = APIRouter()

@router.post("/books/", tags=['books'], response_model=Book)
def create_book(book: Book, session: SessionDep):
    session.add(book)
    session.commit()
    session.refresh(book)
    return book


@router.get("/books/", tags=['books'], response_model=list[Book])
def read_books(session: SessionDep):
    books = session.exec(select(Book)).all()
    return books

@router.get("/books/{book_id}", tags=['books'], response_model=Book)
def read_book(book_id: int, session: SessionDep):
    book = session.get(Book, book_id)
    if not book:
        raise HTTPException(status_code=404, detail='book not found')
    return book

@router.delete("/books/{book_id}")
def delete_book(book_id: int, session: SessionDep):
    book = session.get(Book, book_id)
    if not book:
        raise HTTPException(status_code=404, detail='book not found')
    session.delete(book)
    session.commit()
    return {"ok": True}
