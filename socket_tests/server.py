
import socket

# Server configuration
HOST = input("Enter bind address (127.0.0.1 or 0.0.0.0): ").strip()
PORT = 9000

SERVER_IP = input("Enter this computer's LAN IP: ").strip()

# Create a TCP socket
server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

# Allow the port to be reused after restarting
server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

# Bind the socket to an IP address and port
server_socket.bind((HOST, PORT))

# Start listening for incoming connections
server_socket.listen(5)

print(f"\nServer listening on {HOST}:{PORT}")
print(f"Server LAN IP: {SERVER_IP}")
print("Waiting for clients...\n")

try:
    while True:
        # Accept a new client connection
        client_socket, client_address = server_socket.accept()

        client_ip, client_port = client_address

        print(f"Connected client: {client_ip}:{client_port}")

        with client_socket:
            # Receive the client's message
            message = client_socket.recv(1024).decode("utf-8")

            print(f"Received message: {message}")

            # Classify the connection
            if client_ip == "127.0.0.1" or client_ip == SERVER_IP:
                connection_type = "LOCAL"
            else:
                connection_type = "REMOTE"

            print(f"Connection type: {connection_type}")

            # Send the classification to the client
            client_socket.sendall(connection_type.encode("utf-8"))

        print("Client disconnected.\n")

except KeyboardInterrupt:
    print("\nServer stopped.")

finally:
    server_socket.close()
