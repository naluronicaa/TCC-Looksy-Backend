from flask import Blueprint, jsonify, request
from utils.helper import verificar_token
from models.dash_model import dashboard_resumo

dashboard_bp = Blueprint('dashboard', __name__, url_prefix='/api/dashboard')

@dashboard_bp.route('/resumo', methods=['GET'])
@verificar_token
def get_dashboard_resumo():
    usuario_id = request.usuario_id
    resumo = dashboard_resumo(usuario_id)
    return jsonify(resumo)