run  
```bash
docker compose up --build -d
```
to bring up the database in detached mode

call
```bash
docker exec -it books_db_container psql -U books_user -d books_db
```
and then
```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

use  
```bash
python main.py
```
for the api and the gradio ui (served at `http://localhost:8000`)
