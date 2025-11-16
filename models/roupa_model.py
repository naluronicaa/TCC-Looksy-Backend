from db.database import get_db
from datetime import datetime
import json
from utils.helper import _parse_data

def formatar_roupa(roupa):
    """
    Converte datetime para string legível no retorno JSON.
    """
    roupa = dict(roupa)
    if isinstance(roupa.get("data_criacao"), datetime):
        roupa["data_criacao"] = roupa["data_criacao"].strftime("%Y-%m-%d")
    return roupa

def listar_roupas_usuario(usuario_id):
    db = get_db()
    cursor = db.cursor()
    cursor.execute(
        "SELECT * FROM roupas WHERE usuario_id = %s ORDER BY data_criacao DESC",
        (usuario_id,),
    )
    roupas = cursor.fetchall()
    resultado = []
    for roupa in roupas:
        cursor.execute("SELECT uso FROM usos_roupa WHERE roupa_id = %s", (roupa["id"],))
        usos = cursor.fetchall()
        rdict = formatar_roupa(roupa)
        rdict["usos"] = [u["uso"] for u in usos]
        resultado.append(rdict)
    return resultado


def cadastrar_roupa(usuario_id, data):
    db = get_db()
    cursor = db.cursor()

    data_criacao = _parse_data(data.get("data_criacao")) or datetime.now()

    cursor.execute(
        """
        INSERT INTO roupas (
            usuario_id, nome, categoria, subtipo, cor, tecido,
            estacao_ideal, ocasiao_especifica, genero_uso, faixa_etaria_uso,
            marca, detalhes, foto_uri, recusada, data_criacao
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING id
        """,
        (
            usuario_id,
            data.get("nome"),
            data.get("categoria"),
            data.get("subtipo"),
            data.get("cor"),
            data.get("tecido"),
            data.get("estacao_ideal"),
            data.get("ocasiao_especifica"),
            data.get("genero_uso"),
            data.get("faixa_etaria_uso"),
            data.get("marca"),
            json.dumps(data.get("detalhes"))
            if isinstance(data.get("detalhes"), (dict, list))
            else data.get("detalhes"),
            data.get("foto_uri"),
            data.get("recusada", 0),
            data_criacao,
        ),
    )

    result = cursor.fetchone()
    roupa_id = None
    if result:
        roupa_id = result["id"] if isinstance(result, dict) else result[0]
    db.commit()

    for uso in data.get("usos", []):
        cursor.execute(
            "INSERT INTO usos_roupa (roupa_id, uso) VALUES (%s, %s)",
            (roupa_id, str(uso)),
        )
    db.commit()
    return roupa_id


def obter_roupa_usuario(usuario_id, roupa_id):
    db = get_db()
    cursor = db.cursor()
    cursor.execute(
        "SELECT * FROM roupas WHERE id = %s AND usuario_id = %s",
        (roupa_id, usuario_id),
    )
    roupa = cursor.fetchone()
    if not roupa:
        return None
    cursor.execute("SELECT uso FROM usos_roupa WHERE roupa_id = %s", (roupa_id,))
    usos = cursor.fetchall()
    rdict = formatar_roupa(roupa)
    rdict["usos"] = [u["uso"] for u in usos]
    return rdict


def atualizar_roupa(usuario_id, roupa_id, data):
    """
    Atualiza campos da tabela `roupas` e, opcionalmente, substitui os 'usos'.
    Retorna o dict da roupa atualizada (com 'usos') ou None se não existir/pertencer ao usuário.
    """
    db = get_db()
    cursor = db.cursor()

    cursor.execute(
        "SELECT id FROM roupas WHERE id = %s AND usuario_id = %s",
        (roupa_id, usuario_id),
    )
    existe = cursor.fetchone()
    if not existe:
        return None

    campos_permitidos = {
        "nome",
        "categoria",
        "subtipo",
        "cor",
        "tecido",
        "estacao_ideal",
        "ocasiao_especifica",
        "genero_uso",
        "faixa_etaria_uso",
        "marca",
        "detalhes",
        "foto_uri",
        "recusada",
        "data_criacao",
    }

    dados_roupa = {k: v for k, v in (data or {}).items() if k in campos_permitidos}
    usos_novos = data.get("usos", None)

    if "data_criacao" in dados_roupa:
        parsed = _parse_data(dados_roupa["data_criacao"])
        if parsed:
            dados_roupa["data_criacao"] = parsed
        else:
            del dados_roupa["data_criacao"]

    if dados_roupa:
        set_strs = [f"{k} = %s" for k in dados_roupa.keys()]
        valores = list(dados_roupa.values()) + [roupa_id, usuario_id]
        query = (
            f"UPDATE roupas SET {', '.join(set_strs)} WHERE id = %s AND usuario_id = %s"
        )
        cursor.execute(query, tuple(valores))

    if usos_novos is not None:
        cursor.execute("DELETE FROM usos_roupa WHERE roupa_id = %s", (roupa_id,))
        for uso in usos_novos:
            cursor.execute(
                "INSERT INTO usos_roupa (roupa_id, uso) VALUES (%s, %s)",
                (roupa_id, str(uso)),
            )

    db.commit()
    return obter_roupa_usuario(usuario_id, roupa_id)


def deletar_roupa(usuario_id, roupa_id):
    db = get_db()
    cursor = db.cursor()
    cursor.execute(
        "SELECT * FROM roupas WHERE id = %s AND usuario_id = %s",
        (roupa_id, usuario_id),
    )
    roupa = cursor.fetchone()
    if not roupa:
        return False
    cursor.execute("DELETE FROM usos_roupa WHERE roupa_id = %s", (roupa_id,))
    cursor.execute("DELETE FROM roupas WHERE id = %s", (roupa_id,))
    db.commit()
    return True

def _extract_ids_from_hash_footer(texto: str):
    """
    Pega a última linha que começa com '#PEÇAS:' (ou '#PECAS:')
    e retorna lista de inteiros.
    """
    if not texto:
        return []
    linhas = [l.strip() for l in texto.splitlines() if l.strip()]
    alvo = None
    for l in reversed(linhas):
        up = l.upper()
        if up.startswith("#PEÇAS:") or up.startswith("#PECAS:"):
            alvo = l
            break
    if not alvo:
        return []
    try:
        payload = alvo.split(":", 1)[1]
    except IndexError:
        return []
    ids = []
    for t in payload.split(","):
        t = t.strip()
        try:
            ids.append(int(t))
        except ValueError:
            continue
    return ids


def marcar_recusadas_por_texto(usuario_id, texto):
    """
    Lê os IDs da última linha '#PEÇAS:' do texto e soma +1 em 'recusada'
    para cada roupa do usuário.
    """
    ids = _extract_ids_from_hash_footer(texto)
    if not ids:
        return 0

    db = get_db()
    cursor = db.cursor()
    contador = 0

    for rid in ids:
        cursor.execute(
            "UPDATE roupas SET recusada = COALESCE(recusada, 0) + 1 "
            "WHERE id = %s AND usuario_id = %s",
            (rid, usuario_id),
        )
        contador += cursor.rowcount

    db.commit()
    return contador


def tem_roupas(usuario_id):
    db = get_db()
    cursor = db.cursor()
    cursor.execute(
        "SELECT 1 FROM roupas WHERE usuario_id = %s LIMIT 1",
        (usuario_id,),
    )
    row = cursor.fetchone()
    return row is not None
