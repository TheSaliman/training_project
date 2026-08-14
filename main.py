from fastapi import FastAPI

from training_project.database import create_db_and_tables
from training_project.routers import books, authors, publishers

app = FastAPI()

@app.on_event("startup")
def on_startup():
    create_db_and_tables()

app.include_router(books.router)
app.include_router(authors.router)
app.include_router(publishers.router)
