class ServiceException(Exception):
    def __init__(self, message : str, status_code : int):
        self.message = message
        self.status_code = status_code

class ServiceObjectNotFoundException(ServiceException):
    def __init__(self, message : str = "Object was not found"):
        super().__init__(message, 404)

class ServiceFailedDependencyException(ServiceException):
    def __init__(self, message : str = "Failed dependency"):
        super().__init__(message, 424)

class ServiceNotImplementedException(ServiceException):
    def __init__(self, message : str = "Not implemented"):
        super().__init__(message, 501)

class ServiceUnprocessableContentException(ServiceException):
    def __init__(self, message : str = "Unprocessable content"):
        super().__init__(message, 422)

class ServiceConflictException(ServiceException):
    def __init__(self, message : str = "Conflict"):
            super().__init__(message, 409)