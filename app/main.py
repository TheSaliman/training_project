from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query
from sqlmodel import Session

from app.crawler import crawl_books
from app.crud import save_books, _search_books
from app.database import create_db_and_tables, get_session
from app.models import Book

app = FastAPI(title="Book Crawler API")


@app.on_event("startup")
def on_startup() -> None:
    create_db_and_tables()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/search-books", response_model=list[Book])
def search_books(
    query: Annotated[str, Query(min_length=1)],
    session: Annotated[Session, Depends(get_session)],
) -> list[Book]:
    return _search_books(session, query)


@app.post("/crawl", response_model=dict)
def crawl(
    url: str,
    session: Annotated[Session, Depends(get_session)],
) -> dict:
    books = crawl_books(url)
    inserted = save_books(session, books)
    return {"found": len(books), "inserted": inserted}