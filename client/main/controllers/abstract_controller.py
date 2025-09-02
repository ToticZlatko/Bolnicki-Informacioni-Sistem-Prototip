from abc import ABC, abstractmethod
from queue import Empty as Queue
from utils.protocol import ServerResponse, REQUEST_TYPES, RESPONSE_TYPES

class MethodRegistry():
    def __init__(self):
        self._registry = {}
    
    def register(self, id: str):
        def decorator(method):
            method._registry_id = id
            return method
        return decorator
    
    def register_method(self, id: str, method):
        self._registry.setdefault(id, []).append(method)
    
    def call(self, instance, id, data):
        if id not in self._registry: raise ValueError(f"No method with id '{id}'")
        for method in self._registry.get(id, []):
            if getattr(method, "__self__", None) is instance:
                return method(data)
        raise ValueError(f"No method with id '{id}'")

    def clear(self):
        for key in self._registry.keys():
            self._registry[key] = None
        self._registry.clear()
        self._registry = {}

class AbstractController(ABC):
    SERVER_EVENTS = MethodRegistry()

    def __init__(self, app):
        super().__init__()
        self.app = app
        self._pending_requests = {}
        self._response_timeout = 3
        self._register_methods()
    
    @abstractmethod
    def render(self, surface): pass

    @abstractmethod
    def tick(self, mouse): pass

    @abstractmethod
    def on_event(self, event, mouse, app): pass

    @abstractmethod
    def resize(self, old_window_size, window): pass

    def _register_methods(self):
        for attr_name in dir(self):
            attr = getattr(self, attr_name)
            if callable(attr) and hasattr(attr, "_registry_id"):
                self.SERVER_EVENTS.register_method(attr._registry_id, attr)
    
    def _process_server_events(self):
        responses: Queue = self.app.client_connection.get_responses()
        while not responses.empty():
            try:
                response: ServerResponse = responses.get_nowait()
                self.SERVER_EVENTS.call(self, response.get_name(), response)
            except Exception as e:
                print(f"Server event error: {e}")
                raise e

    def send_server_request(self, app, response_name: str, req_type: int, req_name: str, data):
        app.client_connection.send_request(req_type, req_name, data, response_name, self)
    
    def _enable_button(self, response_name: str):
        if response_name:
            button = self._pending_requests.pop(response_name, None)
            if button:
                button.enable()
    
    def _disable_button(self, response_name: str, button):
        if response_name and button:
            self._pending_requests[response_name] = button.disable()