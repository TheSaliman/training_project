from sqlmodel import Session, select

from app.embedding import embed_texts
from app.models import Book, BookEmbedding


def clean_persian_text(text: str | None) -> str:
    if not text:
        return ""
    # Standardize Arabic Yeh/Kaf to Persian
    text = text.replace("ي", "ی").replace("ك", "ک")
    # Normalize extra whitespaces
    return " ".join(text.split())

def book_to_searchable_text(book: Book) -> str:
    title = clean_persian_text(book.title)
    author = clean_persian_text(book.author)
    publisher = clean_persian_text(book.publisher)

    # Adding both English tags or simple Persian labels works well
    parts = []
    if title:
        parts.append(f"عنوان: {title}")
    if author:
        parts.append(f"نویسنده: {author}")
    if publisher:
        parts.append(f"ناشر: {publisher}")
        
    return "\n".join(parts)


# def index_book(session: Session, book: Book) -> BookEmbedding:
#     searchable_text = book_to_searchable_text(book)
#     vector = embed_text(searchable_text)

#     existing = session.exec(
#         select(BookEmbedding).where(
#             BookEmbedding.book_id == book.id
#         )
#     ).first()

#     if existing:
#         existing.searchable_text = searchable_text
#         existing.embedding = vector
#         embedding_record = existing
#     else:
#         embedding_record = BookEmbedding(
#             book_id=book.id,
#             searchable_text=searchable_text,
#             embedding=vector,
#         )
#         session.add(embedding_record)

#     session.commit()
#     session.refresh(embedding_record)

#     return embedding_record



def index_all_books(
    session: Session,
    batch_size: int = 32,
) -> int:
    books = session.exec(select(Book)).all()
    total_indexed = 0

    for start in range(0, len(books), batch_size):
        batch = books[start:start + batch_size]

        texts = [
            book_to_searchable_text(book)
            for book in batch
        ]

        vectors = embed_texts(texts)

        for book, text, vector in zip(batch, texts, vectors):
            existing = session.exec(
                select(BookEmbedding).where(
                    BookEmbedding.book_id == book.id
                )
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