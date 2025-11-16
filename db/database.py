import psycopg2
import psycopg2.extras
from flask import g
from config import DB_CONFIG

def get_db():
    """
    Retorna a conexão com o banco de dados PostgreSQL da AWS.
    Cria uma nova conexão se não existir no contexto do Flask.
    """
    if 'db' not in g:
        g.db = psycopg2.connect(
            host=DB_CONFIG['host'],
            database=DB_CONFIG['database'],
            user=DB_CONFIG['user'],
            password=DB_CONFIG['password'],
            port=DB_CONFIG.get('port', 5432)
        )
        g.db.cursor_factory = psycopg2.extras.RealDictCursor
    return g.db

def close_db(e=None):
    """
    Fecha a conexão com o banco de dados.
    """
    db = g.pop('db', None)
    if db is not None:
        db.close()

def get_cursor():
    """
    Retorna um cursor do banco de dados.
    Útil pra executar queries.
    """
    db = get_db()
    return db.cursor(cursor_factory=psycopg2.extras.RealDictCursor)