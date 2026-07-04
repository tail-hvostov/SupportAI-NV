from web.routes.api import api_bp, api
from web.routes.views import views_bp
from web.routes.errors import errors_bp
from flask_cors import CORS
import os
from flask import Flask
from web.constants import (
    TEMPLATE_FOLDER,
    STATIC_FOLDER,
    UPLOADS_FOLDER
)

app = Flask(
    __name__,
    template_folder=TEMPLATE_FOLDER,
    static_folder=STATIC_FOLDER
)

CORS(app)
os.makedirs(UPLOADS_FOLDER, exist_ok=True)

app.register_blueprint(views_bp)
app.register_blueprint(api_bp, url_prefix='/api')
app.register_blueprint(errors_bp)
api.register(app)

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=8000)