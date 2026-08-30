import gradio as gr
import httpx

from dotenv import load_dotenv
import os

load_dotenv()

_host = os.getenv("FASTAPI_HOST", "http://127.0.0.1").rstrip("/")
_port = os.getenv("FASTAPI_PORT", "8000")
FASTAPI_BASE = (_host if _host.startswith("http") else f"http://{_host}") + f":{_port}"


def run_crawl(url):
    if not url.strip():
        return [], "Type an URL!"
    try:
        resp = httpx.post(
            f"{FASTAPI_BASE}/books/crawl",
            params={"url": url},
            timeout=300.0,
        )
        resp.raise_for_status()
        result = resp.json()
    except Exception as exc:
        return "", f"crawl failed to start: {exc}"

    return result, ""


def load_filters():
    try:
        resp = httpx.get(f"{FASTAPI_BASE}/books/filters", timeout=10.0)
        resp.raise_for_status()
        data = resp.json()
    except Exception:
        return gr.update(choices=[]), gr.update(choices=[])

    authors = [("All", "")] + [(a, a) for a in data.get("authors", [])]
    publishers = [("All", "")] + [(p, p) for p in data.get("publishers", [])]
    return gr.update(choices=authors), gr.update(choices=publishers)


def search_books(query: str, limit: int, mode: str, author: str, publisher: str):
    if mode == "Keyword":
        params = {"limit": limit, "offset": 0}
        if query.strip():
            params["query"] = query
        if author:
            params["author"] = author
        if publisher:
            params["publisher"] = publisher
        try:
            resp = httpx.get(
                f"{FASTAPI_BASE}/books/search",
                params=params,
                timeout=10.0
            )
            resp.raise_for_status()
            results = resp.json()
        except Exception as exc:
            return [], f"search failed: {exc}", []
    else:
        if not query.strip():
            return [], "Semantic search needs a query.", []
        try:
            resp = httpx.get(
                f"{FASTAPI_BASE}/books/semantic-search",
                params={"query": query, "limit": limit},
                timeout=10
            )
            resp.raise_for_status()
            results = resp.json()
        except Exception as exc:
            return [], f"search failed: {exc}", []

    rows = [[b['title'], b['author']] for b in results]
    book_ids = [b['id'] for b in results]
    return rows, f"{len(rows)} results", book_ids


def _cover_html(url):
    if not url:
        return '<p style="color:#888">No cover available</p>'
    return f'<img src="{url}" style="max-height:220px;border-radius:4px">'


def on_row_select(evt: gr.SelectData, book_ids: list[int]):
    try:
        index = evt.index[0]
        book_id = book_ids[index]
    except (TypeError, IndexError, KeyError):
        return "Select a book row.", _cover_html(None), [], []

    try:
        resp = httpx.get(f"{FASTAPI_BASE}/books/{book_id}", timeout=10.0)
        resp.raise_for_status()
        book = resp.json()
    except Exception as exc:
        return f"failed to load book: {exc}", _cover_html(None), [], []

    rows = []
    state = []
    first_cover = None
    for e in book.get('editions') or []:
        if first_cover is None and e.get('cover_url'):
            first_cover = e['cover_url']
        rows.append([
            e.get('publisher'),
            e.get('translator'),
            e.get('year'),
            e.get('pages'),
            e.get('shabak'),
            e.get('source_url'),
        ])
        state.append({
            'cover_url': e.get('cover_url'),
            'publisher': e.get('publisher'),
            'year': e.get('year'),
            'shabak': e.get('shabak'),
            'pages': e.get('pages'),
            'description': e.get('description'),
        })

    title = f"## {book['title']}"
    if book.get('author'):
        title += f"\n**{book['author']}**"
    return title, _cover_html(first_cover), rows, state


def on_edition_select(evt: gr.SelectData, editions_state: list[dict]):
    try:
        index = evt.index[0]
        e = editions_state[index]
    except (TypeError, IndexError, KeyError):
        return _cover_html(None), "_Select an edition._"
    description = e.get('description') or '_No description available._'
    header = f"**{e.get('publisher') or 'Publisher unknown'}**"
    meta = [m for m in [
        f"سال {e['year']}" if e.get('year') else None,
        f"{e['pages']} pages" if e.get('pages') else None,
        f"شابک: {e['shabak']}" if e.get('shabak') else None,
    ] if m]
    if meta:
        header += f"  —  {', '.join(meta)}"
    return _cover_html(e.get('cover_url')), f"{header}\n\n{description}"


def build_ui() -> gr.Blocks:
    with gr.Blocks(title="Book Crawler") as demo:
        gr.Markdown("## Book Crawler Application (Crawl and Search)")

        with gr.Tab("Crawl"):
            url_in = gr.Textbox(label="Start URL")
            crawl_btn = gr.Button("Crawl", variant="primary")
            crawl_result = gr.Textbox(label="Result")
            crawl_error = gr.Textbox(label="Errors")

            crawl_btn.click(run_crawl, [url_in], [crawl_result, crawl_error])

        with gr.Tab("Search"):
            q_in = gr.Textbox(label="Query (title / author / publisher)")
            mode_in = gr.Radio(
                ["Keyword", "Semantic"],
                label="Mode",
                info="keyword looks for the exact words and semantic looks for similarity"
            )
            author_in = gr.Dropdown(choices=[], label="Author filter", value=None)
            publisher_in = gr.Dropdown(choices=[], label="Publisher filter", value=None)
            limit_in = gr.Slider(1, 50, value=10, step=1, label="Limit")
            book_ids_state = gr.State([])

            refresh_filters = gr.Button("Refresh filters")
            refresh_filters.click(load_filters, outputs=[author_in, publisher_in])

            search_btn = gr.Button("Search", variant="primary")
            status = gr.Markdown()
            table = gr.DataFrame(
                headers=["Title", "Author"],
                interactive=False,
            )
            search_btn.click(
                search_books,
                [q_in, limit_in, mode_in, author_in, publisher_in],
                [table, status, book_ids_state],
            )
            gr.Markdown("Click a book to see its editions.")
            selected_book = gr.Markdown()
            editions_state = gr.State([])
            with gr.Row():
                cover_html = gr.HTML()
                editions_table = gr.DataFrame(
                    headers=["Publisher", "Translator", "Year", "Pages", "Shabak", "Source"],
                    interactive=False,
                )
            edition_detail = gr.Markdown()
            table.select(
                on_row_select,
                [book_ids_state],
                [selected_book, cover_html, editions_table, editions_state],
            )
            editions_table.select(
                on_edition_select,
                [editions_state],
                [cover_html, edition_detail],
            )
            demo.load(load_filters, outputs=[author_in, publisher_in])

    return demo
