from datetime import datetime, timezone
import pickle

class REQUEST_TYPES():
    UPDATE = 1
    READ = 2
    TOKEN_REFRESH = 3

class RESPONSE_TYPES():
    FAILURE = 1
    SUCCESS = 2
    DATA = 3
    NEW_TOKEN = 4

class Token():
    def __init__(self, issued_time, lifespan, server_key, user_info: dict = None):
        self.__issued_time = issued_time#datetime.now()
        self.__lifespan = lifespan
        self.sign(server_key)
        self.__user_info = user_info

    def validate(self, server_key):
        return self.__signature == server_key and not self.is_expired()
    
    def is_expired(self):
        expires_at_unix = self.__issued_time + self.__lifespan
        current_unix = int(datetime.now(timezone.utc).timestamp())
        return  current_unix >= expires_at_unix
    
    def should_renew(self, buffer_seconds): #is it expiring within a timeframe
        expires_at_unix = self.__issued_time + self.__lifespan
        current_unix = int(datetime.now(timezone.utc).timestamp())
        return expires_at_unix - current_unix <= buffer_seconds

    def sign(self, key):
        self.__signature = key
    
    def get_user_info(self):
        return self.__user_info
    
    def refresh_token(self, issued_time, server_key):
        if self.__signature == server_key:
            self.__issued_time = issued_time
    
class ServerRequest():
    def __init__(self, request_type: int, request_name: str, content: object, token: Token, response_name: str):
        self._request_type = request_type
        self._name = request_name
        self.__content = self._dump_content(content) if content else None
        self.__token = self._dump_content(token) if token else None
        self.__response_name = response_name

    def _dump_content(self, data: object): 
        return pickle.dumps(data) if data  else None
    
    def load(self):
        self.__content = pickle.loads(self.__content) if self.__content else None
        self.__token = pickle.loads(self.__token) if self.__token else None
        return self

    def validate_token(self, server_key): 
        return self.__token.validate(server_key)
    
    def get_type(self): 
        return self._request_type
    
    def get_name(self): 
        return self._name
    
    def get_content(self): 
        return self.__content
    
    def get_response_name(self):
        return self.__response_name
    
class ServerResponse():
    def __init__(self, response_name: str, response_type: int, content: object, token: Token = None):
        self._response_name = response_name
        self._type = response_type
        self.__content = self._dump_content(content) if content else None
        self.__token = self._dump_content(token) if token else None
        self.__end_of_message = False

    def _dump_content(self, data: object): 
        return pickle.dumps(data) if data else None
    
    def load(self):
        self.__content = pickle.loads(self.__content) if self.__content else None
        self.__token = pickle.loads(self.__token) if self.__token else None
        return self
    
    def get_name(self):
        return self._response_name

    def get_type(self): 
        return self._type
    
    def get_token(self):
        return self.__token
    
    def get_content(self, token: Token = None):
        if self._type == RESPONSE_TYPES.FAILURE: return self.__content
        if token: self.__token = token
        if not self.__token: return None
        return self.__content if not self.__token.is_expired() else None
    
    def set_as_end(self):
        self.__end_of_message = True
    
    def is_end_of_message(self):
        return self.__end_of_message

class ServerErrorEvent(ServerResponse):
    def __init__(self, response_name, response_type, content, token = None):
        self._response_name = response_name
        self._type = response_type
        self.__content = content
    
    def get_content(self, token: Token = None):
        return self.__content