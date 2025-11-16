from flask import Blueprint, request, jsonify
from utils.helper import verificar_token
from models.roupa_model import (
    listar_roupas_usuario,
    cadastrar_roupa,
    deletar_roupa,
    marcar_recusadas_por_texto,
    atualizar_roupa,
    tem_roupas
)

roupas_bp = Blueprint('roupas', __name__, url_prefix='/api/roupas')

@roupas_bp.route('/', methods=['GET'])
@verificar_token
def get_roupas():
    usuario_id = request.usuario_id
    roupas = listar_roupas_usuario(usuario_id)
    return jsonify(roupas)

@roupas_bp.route('/', methods=['POST'])
@verificar_token
def post_roupa():
    usuario_id = request.usuario_id
    data = request.json
    roupa_id = cadastrar_roupa(usuario_id, data)
    return jsonify({'message': 'Roupa cadastrada!', 'id': roupa_id})

@roupas_bp.route('/marcar-recusadas', methods=['POST'])
@verificar_token
def marcar_rejeitadas():
    usuario_id = request.usuario_id
    body = request.get_json(silent=True) or {}
    texto = body.get("texto_sugestao", "")

    linhas = marcar_recusadas_por_texto(usuario_id, texto)
    return jsonify({
        "message": "Atualizado com sucesso",
        "linhas_atualizadas": linhas
    })

@roupas_bp.route('/<int:roupa_id>', methods=['DELETE'])
@verificar_token
def delete_roupa(roupa_id):
    usuario_id = request.usuario_id
    sucesso = deletar_roupa(usuario_id, roupa_id)
    if not sucesso:
        return jsonify({'message': 'Roupa não encontrada ou não pertence ao usuário'}), 404
    return jsonify({'message': 'Roupa deletada com sucesso!'})

@roupas_bp.route('/<int:roupa_id>', methods=['PATCH', 'PUT'])
@verificar_token
def patch_roupa(roupa_id):
    usuario_id = request.usuario_id
    payload = request.get_json(silent=True) or {}

    roupa_atualizada = atualizar_roupa(usuario_id, roupa_id, payload)
    if roupa_atualizada is None:
        return jsonify({'message': 'Roupa não encontrada ou não pertence ao usuário'}), 404

    return jsonify({
        'message': 'Roupa atualizada com sucesso!',
        'roupa': roupa_atualizada
    })

@roupas_bp.route('/tem', methods=['GET'])
@verificar_token
def get_tem_roupas():
    usuario_id = request.usuario_id
    existe = tem_roupas(usuario_id)
    return jsonify({"tem_roupas": existe})