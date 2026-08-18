import re
from sqlmodel import Session, select

from app.embedding import embed_passages
from app.models import Book, BookEmbedding


def clean_persian_text(text: str | None) -> str:
    if not text:
        return ""
    text = text.replace("ي", "ی").replace("ك", "ک")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def book_to_searchable_text(book: Book) -> str:
    """Prepare Persian structured metadata."""
    title = clean_persian_text(book.title)
    author = clean_persian_text(book.author)
    publisher = clean_persian_text(book.publisher)

    parts = []
    if title:
        parts.append(f"عنوان: {title}")
    if author:
        parts.append(f"نویسنده: {author}")
    if publisher:
        parts.append(f"ناشر: {publisher}")

    return "\n".join(parts)

def index_all_books(session: Session, batch_size: int = 32) -> int:
    books = session.exec(select(Book)).all()
    total_indexed = 0

    for start in range(0, len(books), batch_size):
        batch = books[start:start + batch_size]
        texts = [book_to_searchable_text(b) for b in batch]

        # Embed using the passage-prefix embedder
        vectors = embed_passages(texts, batch_size=batch_size)

        for book, text, vector in zip(batch, texts, vectors):
            existing = session.exec(
                select(BookEmbedding).where(BookEmbedding.book_id == book.id)
            ).first()

            if existing:
                existing.searchable_text = text
                existing.embedding = vector
            else:
                session.add(
                    BookEmbedding(
                        book_id=book.id,
                        searchable_text=text,
                        embedding=vector,
                    )
                )
            total_indexed += 1

        session.commit()

    return total_indexed
