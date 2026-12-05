
import socket

PORT = 9000

# Ask which server to connect to
SERVER_IP = input("Enter server IP: ").strip()

try:
    # Create a TCP socket
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as client_socket:

        # Prevent indefinite waiting if the server is unreachable
        client_socket.settimeout(10)

        # Connect to the server
        client_socket.connect((SERVER_IP, PORT))

        print(f"\nConnected to server at {SERVER_IP}:{PORT}")

        print(f"Client socket: {client_socket.getsockname()}")

        input("TCP connection established. Press Enter to send message...")

        # Send a message
        message = "Hello from MediConnect client"

        client_socket.sendall(message.encode("utf-8"))

        print(f"Sent: {message}")

        # Receive the server's response
        response = client_socket.recv(1024).decode("utf-8")

        print(f"Server response: {response}")

except ConnectionRefusedError:
    print("Connection refused. The server is not listening at this address.")

except TimeoutError:
    print("Connection timed out. Check the network and firewall.")

except OSError as error:
    print(f"Connection error: {error}")
