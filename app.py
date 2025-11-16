from flask import Flask
from flask_cors import CORS
from routes.roupas_routes import roupas_bp
from routes.usuarios_routes import usuarios_bp
from routes.looks_routes import looks_bp
from routes.ia_routes import sugestao_bp
from routes.dash_routes import dashboard_bp

app = Flask(__name__)
app.config.from_pyfile('config.py')

CORS(app)

app.register_blueprint(roupas_bp)
app.register_blueprint(usuarios_bp)
app.register_blueprint(looks_bp)
app.register_blueprint(sugestao_bp)
app.register_blueprint(dashboard_bp)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
