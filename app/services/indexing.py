import re
from sqlmodel import Session, select

from app.services.embedding import embed_passages
from app.models import Book, BookEmbedding, Edition


def clean_persian_text(text: str | None) -> str:
    if not text:
        return ""
    text = text.replace("ي", "ی").replace("ك", "ک")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def book_to_searchable_text(book: Book, editions: list[Edition] | None = None) -> str:
    """Prepare Persian structured metadata for a book and its editions."""
    title = clean_persian_text(book.title)
    author = clean_persian_text(book.author)

    parts = []
    if title:
        parts.append(f"عنوان: {title}")
    if author:
        parts.append(f"نویسنده: {author}")

    publishers = sorted(
        {clean_persian_text(e.publisher) for e in (editions or []) if e.publisher}
    )
    if publishers:
        parts.append(f"ناشر: {'، '.join(publishers)}")

    return "\n".join(parts)


def embed_books(session: Session, books: list[Book]) -> int:
    """Embed the given books, upserting BookEmbedding rows. Does not commit."""
    if not books:
        return 0

    session.flush()
    ids = [book.id for book in books]
    edition_rows = session.exec(
        select(Edition).where(Edition.book_id.in_(ids))
    ).all()
    editions_by_book: dict[int, list[Edition]] = {}
    for row in edition_rows:
        editions_by_book.setdefault(row.book_id, []).append(row)

    texts = {
        book.id: book_to_searchable_text(book, editions_by_book.get(book.id, []))
        for book in books
    }

    existing_rows = session.exec(
        select(BookEmbedding).where(BookEmbedding.book_id.in_(list(texts)))
    ).all()
    existing = {row.book_id: row for row in existing_rows}

    needs = [
        (book, texts[book.id])
        for book in books
        if existing.get(book.id) is None
        or existing[book.id].searchable_text != texts[book.id]
    ]
    if not needs:
        return 0

    vectors = embed_passages([text for _, text in needs])

    for (book, text), vector in zip(needs, vectors):
        row = existing.get(book.id)
        if row is None:
            session.add(
                BookEmbedding(
                    book_id=book.id,
                    searchable_text=text,
                    embedding=vector,
                )
            )
        else:
            row.searchable_text = text
            row.embedding = vector

    return len(needs)


def index_all_books(session: Session, batch_size: int = 32) -> int:
    books = session.exec(select(Book)).all()
    total_indexed = 0

    for start in range(0, len(books), batch_size):
        batch = books[start:start + batch_size]
        total_indexed += embed_books(session, batch)
        session.commit()

    return total_indexed
