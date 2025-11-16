import bcrypt
from db.database import get_db

def criar_usuario(nome, email, senha, idade=None, sexo=None, biotipo=None, imagem_url=None):
    db = get_db()
    cursor = db.cursor()

    cursor.execute("SELECT id FROM usuarios WHERE email = %s", (email,))
    if cursor.fetchone():
        raise ValueError("E-mail já cadastrado")

    hashed = bcrypt.hashpw(senha.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    cursor.execute(
        '''
        INSERT INTO usuarios (
            nome, email, senha, idade, sexo, biotipo, imagem_url
        ) VALUES (%s, %s, %s, %s, %s, %s, %s)
        RETURNING id
        ''',
        (nome, email, hashed, idade, sexo, biotipo, imagem_url)
    )
    db.commit()
    result = cursor.fetchone()
    return result['id'] if result else None


def obter_usuario_por_id(usuario_id):
    db = get_db()
    cursor = db.cursor()
    cursor.execute('SELECT * FROM usuarios WHERE id = %s', (usuario_id,))
    return cursor.fetchone()

def obter_usuario_por_email(email):
    db = get_db()
    cursor = db.cursor()
    cursor.execute('SELECT * FROM usuarios WHERE email = %s', (email,))
    return cursor.fetchone()

def atualizar_usuario(usuario_id, nome=None, email=None, idade=None, sexo=None, biotipo=None, imagem_url=None):
    db = get_db()
    cursor = db.cursor()
    campos = []
    valores = []

    if nome is not None:
        campos.append('nome = %s')
        valores.append(nome)
    if email is not None:
        campos.append('email = %s')
        valores.append(email)
    if idade is not None:
        campos.append('idade = %s')
        valores.append(idade)
    if sexo is not None:
        campos.append('sexo = %s')
        valores.append(sexo)
    if biotipo is not None:
        campos.append('biotipo = %s')
        valores.append(biotipo)
    if imagem_url is not None:
        campos.append('imagem_url = %s')
        valores.append(imagem_url)

    if not campos:
        return 0

    valores.append(usuario_id)
    query = f'UPDATE usuarios SET {", ".join(campos)} WHERE id = %s'
    cursor.execute(query, tuple(valores))
    db.commit()
    return cursor.rowcount

def atualizar_senha(usuario_id, senha_antiga, nova_senha):
    db = get_db()
    usuario = obter_usuario_por_id(usuario_id)

    if not usuario:
        return False

    if not bcrypt.checkpw(senha_antiga.encode("utf-8"), usuario["senha"].encode("utf-8")):
        return False

    hashed = bcrypt.hashpw(nova_senha.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    cursor = db.cursor()
    cursor.execute('UPDATE usuarios SET senha = %s WHERE id = %s', (hashed, usuario_id))
    db.commit()
    return True

def deletar_usuario(usuario_id):
    db = get_db()
    cursor = db.cursor()

    cursor.execute('SELECT id FROM roupas WHERE usuario_id = %s', (usuario_id,))
    roupa_ids = cursor.fetchall()
    for r in roupa_ids:
        cursor.execute('DELETE FROM usos_roupa WHERE roupa_id = %s', (r['id'],))

    cursor.execute('DELETE FROM roupas WHERE usuario_id = %s', (usuario_id,))

    cursor.execute('DELETE FROM looks WHERE usuario_id = %s', (usuario_id,))

    cursor.execute('DELETE FROM usuarios WHERE id = %s', (usuario_id,))

    db.commit()

def atualizar_imagem_usuario(usuario_id, imagem_url):
    db = get_db()
    cursor = db.cursor()
    cursor.execute('UPDATE usuarios SET imagem_url = %s WHERE id = %s', (imagem_url, usuario_id))
    db.commit()
    return True