import jwt
from datetime import datetime, timedelta
from flask import request, jsonify
from config import SECRET_KEY
from email.utils import parsedate_to_datetime


def gerar_token(usuario_id):
    payload = {
        'usuario_id': usuario_id,
        'exp': datetime.utcnow() + timedelta(hours=24)  
    }
    return jwt.encode(payload, SECRET_KEY, algorithm='HS256')


def verificar_token(f):
    def wrapper(*args, **kwargs):
        token = None
        if 'Authorization' in request.headers:
            bearer = request.headers['Authorization']
            token = bearer.replace('Bearer ', '')
        if not token:
            return jsonify({'message': 'Token não fornecido'}), 401

        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=['HS256'])
            request.usuario_id = payload['usuario_id']
        except jwt.ExpiredSignatureError:
            return jsonify({'message': 'Token expirado'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'message': 'Token inválido'}), 401

        return f(*args, **kwargs)

    wrapper.__name__ = f.__name__
    return wrapper


def _parse_data(valor):
    if not valor:
        return None

    if isinstance(valor, datetime):
        return valor

    if isinstance(valor, (int, float)):
        try:
            return datetime.fromtimestamp(valor)
        except Exception:
            pass

    if isinstance(valor, str):
        s = valor.strip()
        # ISO
        try:
            return datetime.fromisoformat(s)
        except Exception:
            pass
        # GMT/RFC
        try:
            return parsedate_to_datetime(s)
        except Exception:
            pass
        # formatos comuns
        for fmt in [
            "%Y-%m-%d",
            "%Y-%m-%dT%H:%M:%S",
            "%Y-%m-%d %H:%M:%S",
            "%a, %d %b %Y %H:%M:%S %Z",
            "%d/%m/%Y",
        ]:
            try:
                return datetime.strptime(s, fmt)
            except Exception:
                continue

    return None
