import socket, errno, struct
from threading import Thread, Event
from pathlib import Path

from utils.logger import Logger
from utils.pooled_database import PooledDatabase
from utils.protocol import *
from response_generator import RESPONSE_REGISTRY, ResponseGenerator

BUFFER_SIZE = 4096

class Server(Thread):
    def __init__(self):
        Thread.__init__(self)
        self.server_socket = None
        self.server_running = False

        self.address = socket.gethostbyname(socket.gethostname())
        self.max_backlog = 20
        self.port = 3001

        print(f"Server address: {self.address}")

        self.db = PooledDatabase(
            user = "root",
            password = "password",
            host = "localhost",
            database = "BIS",
            port = 3306
        ).create_pool()

        self._token_validation_key = "fish"
        self._updater_process_flag = Event()
        self.updaters = 0
        self.clients = []
        self.release_database()

    def create_server(self):
        try:
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.bind((self.address, self.port))
            self.server_socket.listen(self.max_backlog)
            Logger.log("Server: Server successfully created!")
            Logger.log("Server: Address is '" + self.address + "'")
            return True
        except Exception as e:
            Logger.log("Program: Error while creating server...")
            Logger.log("ProgramError: " + str(e))
            return False
    
    def listen(self, port: int = None):
        if port and isinstance(port, int):
            self.port = port
        elif port and not isinstance(port, int):
            raise ValueError("Port should be a number!")
        
        if not self.server_socket:
            attempt = 0
            while not self.create_server() and attempt < 3: 
                attempt += 1
            if attempt >= 3: return
        
        self.start()
    
    def run(self):
        self.server_running = True
        Logger.log(f"Server: Listening for connections on port: {self.port}\n")
        while True:
            try:
                self.clients.append(RequestHandler(self.server_socket.accept(), self))
                Logger.log("Server: New client connected.")
                Logger.log("Server: Number of connected clients is: " + str(self.num_of_clients()))
            except socket.error as err:
                if err.errno == errno.WSAENOTSOCK or self.server_socket == None: #10038 An operation was attempted on something that is not a socket
                    Logger.log("Server: Stopped listening for connections.")
                    break
                Logger.log("ServerSocketError: " + err.strerror)
            except Exception as e:
                error = str(e)
                Logger.log("ServerError: " + error)
        
        Logger.save_to_file(log_folder = Path(Path(__file__).resolve().parents[0] / "logs"))

    def deactivate_server(self):
        Logger.log("Server: Closing connections and stopping processes...")
        
        self.db.close_any_remaining_connections()
        
        if self.server_socket:
            self.server_socket.close()
            self.server_socket = None
            Logger.log("Server: Closed server socket.")

        Logger.log("Server successfully deactivated.")
        self.server_running = False
    
    @property
    def token_key(self):
        return f"#$%&/&%$#$%&{self._token_validation_key}12345678987654321"

    def generate_token(self):
        now = datetime.now(timezone.utc)
        unix_time = int(now.timestamp())
        lifespan = 15 * 60
        return Token(unix_time, lifespan, self.token_key)
    
    def num_of_clients(self):
        return len(self.clients)
    
    def get_socket(self):
        return self.server_socket
    
    def get_address(self):
        return self.address
    
    def set_max_backlog(self, max):
        self.max_backlog = max
        if self.server_socket:
            self.server_socket.listen(max)
        Logger.log(f"Program: Server client capacity set to: {max}")
    
    def set_port(self, port):
        self.port = port
    
    def is_running(self):
        return self.server_running
    
    def lock_database(self):
        self._updater_process_flag.clear()

    def release_database(self):
        self._updater_process_flag.set()

    def wait_for_database(self, request_type, timeout: float = 2): #returns True if wait timed out
        timedout = False
        match(request_type):
            case REQUEST_TYPES.READ:
                while self.updaters > 0:
                    timedout = not self._updater_process_flag.wait(timeout = timeout)
                #if self.updaters > 0: timedout = True
            case _:
                timedout = not self._updater_process_flag.wait(timeout = timeout)
        return timedout
    
    def add_updater(self):
        self.updaters += 1
        return self
    
    def remove_updater(self):
        self.updaters = max(0, self.updaters - 1)
        self.release_database()
        return self
    
    def generate_daily_token_key(self):
        pass


class RequestHandler(Thread):
    def __init__(self, client, server: Server):
        Thread.__init__(self)
        self.daemon = True
        
        self.server = server
        self.socket = client[0]
        self.address = client[1]

        self.connection_established = True
        self.start()

    def run(self):
        Logger.log("Server: Receieved request from client.")
        try:
            request = self._receieve_request()
            response = self._process_request(request) #serialized
            self._send_response(response)
        except socket.error as err:
            Logger.log(f"Server: Error sending response to client: {self.address}")
            Logger.log(f"Server: Error in handler thread: {self.name}")
            Logger.log(f"ServerSocketError: {err.strerror}")
            if err.errno == errno.WSAECONNRESET:#10054 An existing connection was forcibly closed by the remote host
                self.connection_established = False
            self.socket.close()
        except Exception as e:
            Logger.log(f"Server: Error sending response to client: {self.address}")
            Logger.log(f"Server: Error in handler thread: {self.name}")
            Logger.log("ServerError: " + str(e))
            self.socket.close()
        finally:
            if self in self.server.clients:
                self.server.clients.remove(self)
                Logger.log("Server: Client connection removed.")
    
    def _receieve_request(self) -> ServerRequest:
        req_length = self.socket.recv(4)
        req_length = struct.unpack(">I", req_length)[0]
        request = bytearray()
        while len(request) < req_length:
            chunk = self.socket.recv(min(BUFFER_SIZE, req_length - len(request)))
            if not chunk: raise ConnectionError("Connection closed before full message received.")
            request.extend(chunk)
        return self.unpack_request(request)
    
    def _send_response(self, response: ServerResponse):
        response = self.pack_response(response)
        res_length = len(response)
        self.socket.sendall(struct.pack(">I", res_length))
        chunks = [response[i : i + BUFFER_SIZE] for i in range(0, res_length, BUFFER_SIZE)]
        for chunk in chunks:
            self.socket.sendall(chunk)

    def _process_request(self, request: ServerRequest):
        try:
            match(request.get_type()):
                case REQUEST_TYPES.READ | REQUEST_TYPES.TOKEN_REFRESH: 
                    rg = ResponseGenerator(self, self.server)
                    return RESPONSE_REGISTRY.call(rg, request.get_name(), request)
                case _:
                    self.server.add_updater()
                    rg = ResponseGenerator(self, self.server)
                    response = RESPONSE_REGISTRY.call(rg, request.get_name(), request)
                    self.server.remove_updater()
                    return response
        except Exception as e:
            Logger.log(f"Error: {e}")
            return ServerResponse("error", RESPONSE_TYPES.FAILURE, "Invalid request or internal server error!")
    
    def unpack_request(self, request: bytes) -> ServerRequest:
        request: ServerRequest = pickle.loads(request)
        return request.load()
    
    def pack_response(self, response: ServerResponse) -> bytes:
        return pickle.dumps(response)
    
    def get_client(self) -> tuple:
        return (self.socket, self.address)

    def stop(self):
        self.connection_established = False
        self.socket.close()
        self.socket = None
    
    def is_connected(self):
        return self.connection_established
    
    def set_socket_blocking(self, blocking = False):
        self.socket.setblocking(blocking)