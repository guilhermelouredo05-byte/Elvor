# Elvor — site + painel de orçamentos (Flask)

## Rodar (Windows)
    py -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt
    set ADMIN_PASSWORD=sua-senha-forte
    set SECRET_KEY=uma-chave-longa-e-aleatoria
    set WHATSAPP=5562XXXXXXXXX
    python app.py
Abra http://localhost:5000 — painel em /admin (só funciona com ADMIN_PASSWORD definida).

## Produção
    gunicorn app:app   (Linux)  |  pode hospedar no Render, Railway, PythonAnywhere...
Os pedidos ficam em `elvor.db` (SQLite). Faça backup desse arquivo.
