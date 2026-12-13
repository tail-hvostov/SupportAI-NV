from flask import Blueprint, current_app

views_bp = Blueprint('views', __name__)

@views_bp.route('/')
def index():
    """
    Возвращает новый SPA-клиент, собранный в static/app.
    """
    return current_app.send_static_file('app/index.html')
