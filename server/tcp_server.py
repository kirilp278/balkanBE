import socket
import select
import threading 
# If your seeing errors on the imports they are intentional
import server.settings as settings
from server.urls import url_paths

# This setup is using the main thread to initiate the Listening server on a separate
# thread so that the main can be used for other tasks

class TCPServer:
    def __init__(self, host_ip, host_port, url_paths):
        self.host_ip = host_ip
        self.host_port = host_port
        self.url_paths = url_paths 
        self.server_active = True
        self.buffers = {}
        self.pending = []


    def start_server(self):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as self.server_socket:
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_socket.bind((self.host_ip, self.host_port))
            self.server_socket.listen(128)
            # This ensures that if an operation can't be done instantly it skips it
            self.server_socket.setblocking(False)

            print(f"[+] Balkan Server listening on {self.host_ip}:{self.host_port}")
            self.pending.append(self.server_socket) 

            def delete_socket(sock):
                if sock in self.buffers:
                    del self.buffers[sock]
                self.pending.remove(sock)
                sock.close()
                
            try:
                while self.server_active:
                    readble_sockets, _, _ = select.select(self.pending, [], [])

                    for sock in readble_sockets:
                        if sock is self.server_socket:
                            # Accepts a new client socket and adds it to pending sockets
                            client_socket, _ = self.server_socket.accept()
                            client_socket.setblocking(False)
                            self.pending.append(client_socket)
                            self.buffers[client_socket] = bytearray()
                            
                        else:
                            # The received data is stored in the bytearray in case 
                            # it isn't the entire request
                            data = sock.recv(1024)
                            if data:
                                delete_socket(sock) if len(self.buffers[sock]) > settings.MAX_REQUEST_SIZE else self.buffers[sock].extend(data)

                                # This checks if the request is full 
                                # if "\r\n\r\n" is present that means the request is full
                                if b"\r\n\r\n" in self.buffers[sock]:
                                    response = self.url_paths[data.decode().split('\r\n')[0].split(' ')[1]]()
                                    sock.sendall(f"{response}".encode())
                                    delete_socket(sock)

                            else:
                                # Handle if the socket disconnected
                                delete_socket(sock)
                            
            except Exception as e:
                print(e)
                self.stop_server() if self.server_active else None


    def stop_server(self):
        self.server_socket.shutdown(socket.SHUT_RD)
        self.server_active = False
        self.server_socket.close()


if __name__ != "__main__":
    # Creating the TCP Server instance
    tcp_server = TCPServer(settings.server_host_ip, settings.server_host_port, url_paths)
    # Dedicating a thread for the server 
    server_thread = threading.Thread(target=tcp_server.start_server).start()

    # Waiting for the user to stop the server
    while tcp_server.server_active:
        try:
            tcp_server.stop_server() if input("Type <stop> to stop the server\n") else None
        except KeyboardInterrupt:
            tcp_server.stop_server()

