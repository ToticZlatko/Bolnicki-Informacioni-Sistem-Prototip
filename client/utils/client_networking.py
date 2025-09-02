import socket, errno, time, struct
from threading import Thread, Event
from queue import Queue, Full

from utils.protocol import *

BUFFER_SIZE = 4096

class ClientConnection(Thread):
    def __init__(self, server_address: str = None, port = 3001):
        Thread.__init__(self)
        self.daemon = True
        self.port = port
        self.server_address = server_address
        self.connected = False
        self.abort_attempting = False
        
        self.__token: Token = None
        self._new_token_queue = Queue(1)

        self.responses = Queue()
        self.response_timeout = 5

        self._token_refresher = None
        self._token_refresher_flag = Event()

        self.max_attempts = 3
        self.retry_delay = 0.5

    def connect_to_server(self, address: str = None):
        if address: 
            self.server_address = address
        
        if not self.server_address:
            raise Exception("Client error: No server address has been specified!")
        
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        attempt = 0
        while attempt < self.max_attempts and not self.abort_attempting:
            try:
                s.connect((address, self.port))
                print("Client: Connection established")        
                return s
            except socket.error as err:
                print("Client: Error while connecting to '" + address + "'.")
                print("ClientSocketError: " + err.strerror + "\n") 
                if err.errno == errno.ECONNREFUSED: #connection refused, errno = 10061, No connection could be made because the target machine actively refused it
                    time.sleep(self.retry_delay)
                    print("\nClient: Reattemtping to connect to server...\n")
                    attempt +=1
                    continue
            except Exception as e:
                error = str(e)
                print("Client: Error while connecting to '" + address + "'.")
                print("ClientError: " + error + "\n")
                raise ConnectionError("Error while establishing connection with server.\n")
        
        if self.abort_attempting:
            print("Client: Reconnection attempts aborted.")
            self.abort_attempting = False
            return
        
        if s:
            print("\n\nClient error: Was not able to establish connection with server")
        raise ConnectionError("Error while establishing connection with server.\n")
            
    def send_request(self, type: int = None, name: str = None, data = None, response_name: str = None, controller = None):
        if type and name and data and response_name:
            thread = Thread(target = self._process_communication, args = [type, name, data, response_name, controller], daemon = True)
            thread.start()
        else:
            raise ValueError("Must specify request type and name, data and response name!")
        
    def _process_communication(self, type, name, data, response_name, controller):
        socket = None
        try:
            socket = self.connect_to_server(self.server_address)
            if socket and data:
                self.connected = True
                self._send_request(ServerRequest(type, name, data, self.__token, response_name), socket)
                response = self._receive_response(socket)
                match(response.get_type()):
                    case RESPONSE_TYPES.NEW_TOKEN:
                        self._new_token_queue.put(response, timeout = self.response_timeout)
                    case _:
                        self.add_response(response)
                        #self.responses.put(response, timeout = self.response_timeout)
            else:
                print("Error connecting to server or invalid request!")
                self.add_response(ServerErrorEvent("error", RESPONSE_TYPES.FAILURE, "Greška prilikom uspostavljanja konekcije sa serverom ili napravilan zahtjev!"))
        except Full:
            print(f"Response timed out beacuse queue was full.")
        except ConnectionError as ce:
            print(f"Client2: {str(ce)}")
            self.add_response(ServerErrorEvent("error", RESPONSE_TYPES.FAILURE, "Nemoguće uspostaviti konekciju sa serverom!"))
        except Exception as e:
            self.add_response(ServerErrorEvent("error", RESPONSE_TYPES.FAILURE, "Greška prilikom slanja zahtjeva serveru!"))
        finally:
            self.connected = False
            if controller:
                controller._enable_button(response_name)
            if socket:
                socket.close()
                print("Client: Connection closed.")

    def _send_request(self, request: ServerRequest, socket: socket.socket):
        print("Client: Sending request to server...")
        request = pickle.dumps(request)
        req_length = len(request)
        socket.sendall(struct.pack(">I", req_length))
        chunks = [request[i : i + BUFFER_SIZE] for i in range(0, req_length, BUFFER_SIZE)]
        for chunk in chunks:
            socket.sendall(chunk)
        print("Client: Request sent to server.")
    
    def _receive_response(self, socket: socket.socket) -> ServerResponse:
        res_length = socket.recv(4)
        res_length = struct.unpack(">I", res_length)[0]
        response = bytearray()
        while len(response) < res_length:
            chunk = socket.recv(min(BUFFER_SIZE, res_length - len(response)))
            if not chunk: raise ConnectionError("Connection closed before full message received.")
            response.extend(chunk)
        response = pickle.loads(response)
        response: ServerResponse
        print("Client: Received response from server.")
        return response.load()

    def add_response(self, response: ServerResponse):
        if response:
            self.responses.put(response)
        return self

    def get_response(self, timeout: float = 5):
        return self.responses.get(timeout = timeout)
    
    def get_responses(self) -> dict:
        return self.responses
    
    def save_login_token(self, token):
        self.__token = token
        self.initiate_token_refresher()
    
    def is_connected(self):
        return self.connected
    
    def abort_retries(self):
        self.abort_attempting = True
        return self
    
    def get_token(self):
        return self.__token
    
    def get_renewed_token(self, timeout: float = 3):
        return self._new_token_queue.get(timeout = timeout)
    
    def initiate_token_refresher(self):
        self.stop_token_tracker()
        self._token_refresher_flag.clear()
        self._token_refresher = Thread(target = self.renew_token, daemon = True)
        self._token_refresher.start()
    
    def stop_token_tracker(self):
        if self._token_refresher:
            self._token_refresher_flag.set()
            self._token_refresher.join()
            self._token_refresher = None

    def renew_token(self):
        minutes = 5
        seconds = minutes * 60
        while not self._token_refresher_flag.is_set():
            if self.__token.should_renew(seconds):
                self.send_request(REQUEST_TYPES.TOKEN_REFRESH, "request_token_refresh", self.__token, "success")
                self.__token = self.get_renewed_token().get_token()
                print("Client: Token renewed")
            self._token_refresher_flag.wait(int(seconds * (2 / 3)))