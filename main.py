from fastapi import FastAPI
from gradio.routes import mount_gradio_app

from app.api.routes_books import router as books_router
from app.api.routes_health import router as health_router
from app.database import create_db_and_tables
from app.ui.gradio_app import build_ui
app = FastAPI(title="Book Crawler API")


@app.on_event("startup")
def on_startup() -> None:
    create_db_and_tables()



app.include_router(health_router)
app.include_router(books_router)

mount_gradio_app(app, build_ui(), path="/")


if __name__ == "__main__":
    import os
    import uvicorn
    from dotenv import load_dotenv

    load_dotenv()
    FASTAPI_HOST = str(os.getenv("FASTAPI_HOST"))
    FASTAPI_PORT = int(os.getenv("FASTAPI_PORT"))

    uvicorn.run("main:app", host=FASTAPI_HOST, port=FASTAPI_PORT, reload=True)