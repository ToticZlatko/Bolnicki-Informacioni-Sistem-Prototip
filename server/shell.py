from traceback import format_exception

from main import Server
from utils.logger import Logger

COMMANDS = [
    "activate|start - start server", 
    "deactivate|stop - stop server", 
    "restart - restart the server", 
    "status - server activity", 
    "port - to change the port number on which the server is listening", 
    "exit - exit server program"
]

server = None
port = 3001

print("Server program activated...")
while True:
    try:
        print("")
        command = input("> ")
        match(command):
            case "activate" | "start":
                print("Activating server...")
                server = Server()
                server.listen(port)
                if server.is_alive():
                    print("Server activated.")
                    print(f"Listening on port: {server.port}")
                else:
                    print("Failed to activate server.")
            case "deactivate" | "stop":
                if server.is_alive() if server != None else False:
                    print("Deactivating server...")
                    server.deactivate_server()
                    server.join()
                    server = None
                    print("Server deactivated.")
                else:
                    print("Can not deactivate server, server hasn't been activated.")
            case "restart":
                if server.is_alive() if server != None else False:
                    print("Restarting server...")
                    server.deactivate_server()
                    server.join()
                    server = Server()
                    server.daemon = False
                    server.listen(port)
                    print("Server restarted.")
                    print(f"Listening on port: {server.port}")
                else:
                    print("Can't restart server, server is not active.")
            case "status":
                if server:
                    status = "active" if server.is_running() and server != None else "inactive"
                else:
                    status = "inactive"
                print(f"Server status is '{status}'.")
            case "port":
                new_port = input("New port numer (1024 - 49151): ")
                new_port = int(new_port)
                if (new_port >= 1024 and new_port <= 49151) and isinstance(new_port, int):
                    port = new_port
                    if server.is_alive() if server != None else False:
                        print("Restarting server with new port...")
                        server.deactivate_server()
                        server.join()
                        server = Server()
                        server.daemon = False
                        server.listen(port)
                        print("Server restarted.")
                        print(f"Listening on port: {server.port}")
                    else:
                        print(f"New port set to: {port}")
                else:
                    print("Invalid or incorrect port number")
            case "help":
                for c in COMMANDS:
                    print(c)
                print("")
            case "exit":
                if server.is_alive() if server != None else False:
                    server.deactivate_server()
                    server.join()
                    print("Server deactivated.")
                print("Exiting program...\n")
                break
            case _:
                print("Invalid command.")
                print("Type 'help' to see list of available commands.")
    except Exception as e:
        print(f"Error: {format_exception(e)}")
        print("Closing server shell...")
        quit()
quit()