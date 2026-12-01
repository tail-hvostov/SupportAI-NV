class DAOException(Exception):
    def __init__(self, message : str):
        self.message = message

class DAOObjectNotFoundException(DAOException):
    def __init__(self, message : str = "Object was not found"):
        super().__init__(message)