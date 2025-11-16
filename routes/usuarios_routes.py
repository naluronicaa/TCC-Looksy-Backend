from flask import Blueprint, request, jsonify
import bcrypt 
from models.usuario_model import (
    atualizar_imagem_usuario,
    criar_usuario,
    atualizar_usuario,
    atualizar_senha,
    deletar_usuario,
    obter_usuario_por_email
)
from utils.helper import gerar_token, verificar_token

usuarios_bp = Blueprint('usuarios', __name__, url_prefix='/api/usuarios')

@usuarios_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json(silent=True) or {}
    email = data.get('email')
    senha = data.get('senha')

    if not email or not senha:
        return jsonify({'message': 'Informe e-mail e senha'}), 400

    usuario = obter_usuario_por_email(email)
    if not usuario:
        return jsonify({'message': 'Credenciais inválidas'}), 401

    hash_banco = usuario['senha'] or ''
    try:
        ok = bcrypt.checkpw(senha.encode('utf-8'), hash_banco.encode('utf-8'))
    except Exception:
        ok = False

    if not ok:
        return jsonify({'message': 'Credenciais inválidas'}), 401

    token = gerar_token(usuario['id'])

    usuario_publico = {
        'id': usuario['id'],
        'nome': usuario['nome'],
        'email': usuario['email'],
        'idade': usuario['idade'],
        'sexo': usuario['sexo'],
        'biotipo': usuario['biotipo'],
        'imagem_url': usuario['imagem_url'],
    }
    return jsonify({'token': token, 'usuario': usuario_publico}), 200


@usuarios_bp.route('/', methods=['POST'])
def criar():
    data = request.get_json(silent=True) or {}
    obrigatorios = ('nome', 'email', 'senha')
    if any(not data.get(c) for c in obrigatorios):
        return jsonify({'message': 'Campos obrigatórios: nome, email, senha'}), 400

    try:
        user_id = criar_usuario(
            data['nome'],
            data['email'],
            data['senha'],
            data.get('idade'),
            data.get('sexo'),
            data.get('biotipo'),
            data.get('imagem_url')
        )
        return jsonify({'message': 'Usuário criado!', 'id': user_id}), 201
    except ValueError as ve:
        return jsonify({'message': str(ve)}), 409
    except Exception as e:
        return jsonify({'message': 'Erro ao criar usuário', 'detail': str(e)}), 500


@usuarios_bp.route('/<int:usuario_id>', methods=['PUT'])
@verificar_token
def atualizar_dados(usuario_id):
    if getattr(request, 'usuario_id', None) != usuario_id:
        return jsonify({'message': 'Acesso negado'}), 403

    data = request.get_json(silent=True) or {}
    if 'senha' in data:
        return jsonify({'message': 'Use o endpoint de troca de senha'}), 400

    try:
        sucesso = atualizar_usuario(
            usuario_id,
            data.get('nome'),
            data.get('email'),
            data.get('idade'),
            data.get('sexo'),
            data.get('biotipo'),
            data.get('imagem_url')
        )
        if sucesso:
            return jsonify({'message': 'Dados atualizados com sucesso!'}), 200
        else:
            return jsonify({'message': 'Nada foi atualizado.'}), 400
    except Exception as e:
        return jsonify({'message': 'Erro ao atualizar usuário', 'detail': str(e)}), 500


@usuarios_bp.route('/<int:usuario_id>/senha', methods=['PUT'])
@verificar_token
def trocar_senha(usuario_id):
    if getattr(request, 'usuario_id', None) != usuario_id:
        return jsonify({'message': 'Acesso negado'}), 403

    data = request.get_json(silent=True) or {}
    senha_antiga = data.get('senha_antiga')
    nova_senha = data.get('nova_senha')

    if not senha_antiga or not nova_senha:
        return jsonify({'message': 'Informe senha antiga e nova'}), 400

    try:
        if atualizar_senha(usuario_id, senha_antiga, nova_senha): 
            return jsonify({'message': 'Senha atualizada com sucesso!'}), 200
        else:
            return jsonify({'message': 'Senha antiga incorreta ou usuário não encontrado.'}), 400
    except Exception as e:
        return jsonify({'message': 'Erro ao atualizar senha', 'detail': str(e)}), 500


@usuarios_bp.route('/<int:usuario_id>', methods=['DELETE'])
@verificar_token
def deletar(usuario_id):
    if getattr(request, 'usuario_id', None) != usuario_id:
        return jsonify({'message': 'Acesso negado'}), 403
    try:
        deletar_usuario(usuario_id)
        return jsonify({'message': 'Usuário deletado com sucesso!'}), 200
    except Exception as e:
        return jsonify({'message': 'Erro ao deletar usuário', 'detail': str(e)}), 500


@usuarios_bp.route('/email/<string:email>', methods=['GET'])
@verificar_token
def buscar_usuario_por_email(email):
    usuario = obter_usuario_por_email(email)

    if not usuario:
        return jsonify({'message': 'Usuário não encontrado'}), 404

    if usuario['id'] != request.usuario_id:
        return jsonify({'message': 'Acesso negado'}), 403

    return jsonify({
        'id': usuario['id'],
        'nome': usuario['nome'],
        'email': usuario['email'],
        'idade': usuario['idade'],
        'sexo': usuario['sexo'],
        'biotipo': usuario['biotipo'],
        'imagem_url': usuario['imagem_url'],
    }), 200


@usuarios_bp.route('/<int:usuario_id>/imagem', methods=['PUT'])
@verificar_token
def atualizar_imagem(usuario_id):
    if getattr(request, 'usuario_id', None) != usuario_id:
        return jsonify({'message': 'Acesso negado'}), 403

    data = request.get_json(silent=True) or {}
    if 'imagem_url' not in data:
        return jsonify({'error': 'Campo "imagem_url" é obrigatório.'}), 400

    try:
        sucesso = atualizar_imagem_usuario(usuario_id, data['imagem_url'])
        if sucesso:
            return jsonify({'message': 'Imagem atualizada com sucesso.'}), 200
        else:
            return jsonify({'error': 'Erro ao atualizar imagem.'}), 500
    except Exception as e:
        return jsonify({'error': 'Erro ao atualizar imagem.', 'detail': str(e)}), 500
