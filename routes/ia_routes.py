from flask import Blueprint, request, jsonify
from utils.helper import verificar_token
from models.ia_model import gerar_sugestao_de_look, analisar_roupa_por_base64
from db.database import get_db
from datetime import datetime

sugestao_bp = Blueprint('sugestao', __name__, url_prefix='/api/sugestao')

@sugestao_bp.route('/look', methods=['POST'])
@verificar_token
def sugerir_look():
    """
    Espera JSON:
    - prompt_usuario (str)
    - genero (str)
    - idade (int)
    - biotipo (str)
    - temperatura (float/int)
    - local_evento (str)
    - data_evento (ISO string, ex: "2025-08-25T14:00:00")
    - quer_ousadia (bool)
    - openai_api_key (str)  [opcional se enviar no header X-OpenAI-Key]
    - evitar_ids (array[str|int], opcional)
    """
    data = request.get_json(silent=True) or {}
    usuario_id = request.usuario_id

    api_key = (
        data.get('openai_api_key')
        or data.get('api_key')
        or request.headers.get('X-OpenAI-Key')
    )

    required_fields = [
        'prompt_usuario', 'genero', 'idade', 'biotipo',
        'temperatura', 'local_evento', 'data_evento', 'quer_ousadia'
    ]
    missing = [field for field in required_fields if field not in data]
    if missing:
        return jsonify({'erro': True, 'mensagem': f'Campos obrigatórios faltando: {", ".join(missing)}'}), 400

    if not api_key:
        return jsonify({'erro': True, 'mensagem': 'OpenAI API key não informada. Envie no body ("openai_api_key" ou "api_key") ou no header "X-OpenAI-Key".'}), 400

    # Converte data_evento para datetime
    try:
        data_hora_evento = datetime.fromisoformat(data['data_evento'])
    except Exception:
        return jsonify({'erro': True, 'mensagem': 'Formato de data_evento inválido (esperado ISO: YYYY-MM-DDTHH:MM:SS).'}), 400

    db = get_db()

    resposta = gerar_sugestao_de_look(
        usuario_id=usuario_id,
        genero=str(data['genero']),
        idade=int(data['idade']),
        biotipo=str(data['biotipo']),
        temperatura=float(data['temperatura']) if data.get('temperatura') is not None else None,
        local_evento=str(data['local_evento']),
        data_hora_evento=data_hora_evento,
        prompt_usuario=str(data['prompt_usuario']),
        quer_ousadia=bool(data['quer_ousadia']),
        openai_api_key=api_key,
        db=db,
    )

    # Retorna sempre status 200 (campo 'erro' indica sucesso/erro lógico)
    return jsonify(resposta), 200

@sugestao_bp.route('/analise-visual', methods=['POST'])
@verificar_token
def analise_visual():
    """
    Body:
      {
        "imagem_base64": "data:image/png;base64,AAA..."  // ou "AAA...",
        "api_key": "<OPENAI_KEY>"                       // opcional se enviar no header
      }
    Também aceita header: X-OpenAI-Key: <OPENAI_KEY>
    Retorna: { ok, atributos } sem salvar no banco.
    """
    body = request.get_json(silent=True) or {}
    img_b64 = body.get("imagem_base64")
    api_key = body.get("api_key") or request.headers.get("X-OpenAI-Key")

    if not img_b64:
        return jsonify({"ok": False, "erro": "imagem_base64 obrigatória."}), 400
    if not api_key:
        return jsonify({"ok": False, "erro": 'api_key obrigatória (no body "api_key" ou header "X-OpenAI-Key").'}), 400

    resp = analisar_roupa_por_base64(img_b64, api_key)
    status = 200 if resp.get("ok") else 400
    return jsonify(resp), status
