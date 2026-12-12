from flask import Blueprint, jsonify
from support_ai.web.routes.schemas import ErrorResponse
from support_ai.web.service_exceptions import ServiceException

errors_bp = Blueprint('errors', __name__)

@errors_bp.app_errorhandler(ServiceException)
def handle_service_exception(error : ServiceException):
    response = ErrorResponse(error=error.message)
    return jsonify(response.model_dump()), error.status_code