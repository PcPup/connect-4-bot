import json
import socket
import struct

def send_msg(sock: socket.socket, msg_dict: dict):
    """Serialize a dict to JSON, calculate its length, and send it."""
    data = json.dumps(msg_dict).encode('utf-8')
    # 'I' means an unsigned 4-byte integer
    header = struct.pack('!I', len(data))
    sock.sendall(header + data)

def recv_msg(sock: socket.socket) -> dict | None:
    """Read the 4-byte header, then read the exact size of the JSON message."""
    header = sock.recv(4)
    if not header or len(header) < 4:
        return None
    msg_len = struct.unpack('!I', header)[0]

    # Keep reading until we get the full payload
    data = bytearray()
    while len(data) < msg_len:
        packet = sock.recv(msg_len - len(data))
        if not packet:
            return None
        data.extend(packet)

    return json.loads(data.decode('utf-8'))
