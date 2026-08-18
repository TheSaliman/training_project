import re

from sqlmodel import Session, col, or_, and_, select, text
from app.models import Book
from app.embedding import embed_query
from app.indexing import clean_persian_text

def save_books(session: Session, books: list[dict[str, str]]) -> int:
    inserted = 0
    for item in books:
        existing = session.exec(
            select(Book).where(
                Book.title == item["title"],
                Book.author == item["author"],
                Book.publisher == item["publisher"]
            )
        ).first()

        if existing is None:
            session.add(Book(title=item["title"], author=item["author"], publisher=item["publisher"]))
            inserted += 1

    session.commit()
    return inserted


def _search_books(session, query: str):
    terms = [t for t in re.split(r"\s+", query.strip()) if t]
    if not terms:
        return []

    per_term_clauses = []
    for term in terms:
        pattern = f"%{term}%"
        per_term_clauses.append(
            or_(
                col(Book.title).ilike(pattern),
                col(Book.author).ilike(pattern),
            )
        )

    statement = (
        select(Book)
        .where(and_(*per_term_clauses))
        .order_by(col(Book.title))
    )

    return session.exec(statement).all()


def semantic_search_books(session: Session, query: str, limit: int = 10) -> list[dict]:
    clean_q = clean_persian_text(query)
    if not clean_q:
        return []

    query_vector = embed_query(clean_q)

    sql = text("""
        SELECT
            b.id,
            b.title,
            b.author,
            b.publisher,
            1 - (be.embedding <=> CAST(:query_vector AS vector)) AS similarity
        FROM book_embeddings AS be
        JOIN books AS b ON b.id = be.book_id
        ORDER BY be.embedding <=> CAST(:query_vector AS vector)
        LIMIT :limit
    """)

    rows = session.execute(
        sql,
        {
            "query_vector": str(query_vector),
            "limit": limit,
        },
    ).mappings().all()

    return [dict(row) for row in rows]