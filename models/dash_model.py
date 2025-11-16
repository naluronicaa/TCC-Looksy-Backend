from db.database import get_db

def dashboard_resumo(usuario_id):
    db = get_db()
    cursor = db.cursor()

    # 1. Quantos looks com IA
    cursor.execute(
        "SELECT COUNT(*) as total FROM looks WHERE usuario_id = %s AND origem = 'IA'", (usuario_id,)
    )
    total_ia = cursor.fetchone()['total']

    # 2. Quantos looks salvos manualmente (origem = 'Manual')
    cursor.execute(
        "SELECT COUNT(*) as total FROM looks WHERE usuario_id = %s AND origem = 'Manual'", (usuario_id,)
    )
    total_manual = cursor.fetchone()['total']

    # 4. Looks usados nos últimos 7 dias
    # PostgreSQL usa CURRENT_DATE ao invés de date('now')
    cursor.execute(
        "SELECT COUNT(*) as total FROM looks WHERE usuario_id = %s AND data_uso >= CURRENT_DATE - INTERVAL '6 days'", 
        (usuario_id,)
    )
    total_looks_semana = cursor.fetchone()['total']

    # 5. Total de peças cadastradas
    cursor.execute(
        "SELECT COUNT(*) as total FROM roupas WHERE usuario_id = %s", (usuario_id,)
    )
    total_pecas = cursor.fetchone()['total']

    # 6. Roupas recusadas mais de 10 vezes (considerando campo 'recusada' nas roupas)
    cursor.execute(
        "SELECT COUNT(*) as total FROM roupas WHERE usuario_id = %s AND recusada >= 10", (usuario_id,)
    )
    roupas_recusadas = cursor.fetchone()['total']

    # lista de nomes das roupas muito recusadas
    cursor.execute(
        "SELECT nome FROM roupas WHERE usuario_id = %s AND recusada >= 10", (usuario_id,)
    )
    roupas_recusadas_nomes = cursor.fetchall()
    nomes_muito_recusadas = [row['nome'] for row in roupas_recusadas_nomes if row['nome']]

    return {
        'looks_com_ia': total_ia,
        'looks_manualmente': total_manual,
        'looks_ultimos_7_dias': total_looks_semana,
        'total_pecas': total_pecas,
        'roupas_muito_recusadas': roupas_recusadas,
        'nomes_roupas_muito_recusadas': nomes_muito_recusadas
    }