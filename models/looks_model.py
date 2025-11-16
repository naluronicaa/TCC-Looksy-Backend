from db.database import get_db
from datetime import datetime
from email.utils import parsedate_to_datetime
from utils.helper import _parse_data

def formatar_look(look):
    """
    Converte campos datetime para strings no formato YYYY-MM-DD.
    """
    look = dict(look)
    for campo in ("data_criacao", "data_uso"):
        if isinstance(look.get(campo), datetime):
            look[campo] = look[campo].strftime("%Y-%m-%d")
    return look


def cadastrar_look(usuario_id, data):
    db = get_db()
    cursor = db.cursor()

    data_uso_raw = data.get('data_uso')
    data_uso = _parse_data(data_uso_raw)
    print("data_uso_raw:", data_uso_raw, "-> parsed:", data_uso)

    cursor.execute('''
        INSERT INTO looks (usuario_id, titulo, descricao, origem, imagem_uri, data_uso)
        VALUES (%s, %s, %s, %s, %s, %s)
        RETURNING id
    ''', (
        usuario_id,
        data.get('titulo'),
        data.get('descricao'),
        data.get('origem'),
        data.get('imagem_uri'),
        data_uso
    ))

    result = cursor.fetchone()
   
    look_id = None
    if result is None:
        look_id = None
    elif isinstance(result, dict):
        look_id = result.get('id')
    elif isinstance(result, (list, tuple)):
        look_id = result[0] if len(result) > 0 else None
    else:
        try:
            look_id = getattr(result, 'id', None)
        except Exception:
            look_id = None

    db.commit()
    print("Inserted look_id:", look_id)
    return look_id


def listar_looks_usuario(usuario_id):
    db = get_db()
    cursor = db.cursor()
    cursor.execute('SELECT * FROM looks WHERE usuario_id = %s', (usuario_id,))
    looks = cursor.fetchall()
    return [formatar_look(look) for look in looks]


def listar_looks_recentes(usuario_id, limite=10):
    db = get_db()
    cursor = db.cursor()
    cursor.execute('''
        SELECT * FROM looks
        WHERE usuario_id = %s
        ORDER BY data_criacao DESC
        LIMIT %s
    ''', (usuario_id, limite))
    looks = cursor.fetchall()
    return [formatar_look(look) for look in looks]


def deletar_look(usuario_id, look_id):
    db = get_db()
    cursor = db.cursor()
    cursor.execute('SELECT * FROM looks WHERE id = %s AND usuario_id = %s', (look_id, usuario_id))
    look = cursor.fetchone()

    if not look:
        return False

    cursor.execute('DELETE FROM looks WHERE id = %s', (look_id,))
    db.commit()
    return True


def obter_look_usuario(usuario_id, look_id):
    db = get_db()
    cursor = db.cursor()
    cursor.execute(
        'SELECT * FROM looks WHERE id = %s AND usuario_id = %s',
        (look_id, usuario_id)
    )
    look = cursor.fetchone()
    return formatar_look(look) if look else None


def atualizar_look(usuario_id, look_id, data):
    """
    Atualiza APENAS titulo, descricao e data_uso de um look do usuário.
    Retorna o dict do look atualizado ou None se não existir/pertencer ao usuário.
    """
    db = get_db()
    cursor = db.cursor()

    cursor.execute(
        'SELECT id FROM looks WHERE id = %s AND usuario_id = %s',
        (look_id, usuario_id)
    )
    existe = cursor.fetchone()
    if not existe:
        return None

    campos_permitidos = {'titulo', 'descricao', 'data_uso'}
    campos = {k: v for k, v in (data or {}).items() if k in campos_permitidos}

    if 'data_uso' in campos and campos['data_uso']:
        parsed = _parse_data(campos['data_uso'])
        if parsed:
            campos['data_uso'] = parsed
        else:
            del campos['data_uso']

    if not campos:
        return obter_look_usuario(usuario_id, look_id)

    set_expr = ', '.join(f"{k} = %s" for k in campos.keys())
    valores = list(campos.values()) + [look_id, usuario_id]

    cursor.execute(f'UPDATE looks SET {set_expr} WHERE id = %s AND usuario_id = %s', valores)
    db.commit()

    return obter_look_usuario(usuario_id, look_id)
