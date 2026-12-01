import os
import socket
import struct
import json
import binascii

# --- SEUS DADOS DESCOBERTOS ---
IP_CAMERA = "192.168.0.100" # Confirme se não mudou para .101 ou outro
PORTA = 34567
USUARIO = os.getenv("CAM_USER", "<REDACTED_CAMERA_USER>")
SENHA_FINAL = os.getenv("CAM_PASS", "<REDACTED_CAMERA_PASSWORD>")

def autenticar():
    print(f"[*] Autenticando em {IP_CAMERA} com senha descoberta...")
    
    # Payload JSON
    login_payload = {
        "EncryptType": "MD5",
        "LoginType": "TreeView",
        "PassWord": SENHA_FINAL,
        "UserName": USUARIO,
        "Name": "Login",
        "SessionID": "0x00000000"
    }
    json_str = json.dumps(login_payload).replace(" ", "")
    payload_bytes = json_str.encode('utf-8')
    
    # Cabeçalho reconstruído (XM/Sofia Protocol)
    # Head (ff 00 00 00) + Session(0) + Seq(0) + MsgID(1000/0xe803) + Length
    head = b'\xff\x00\x00\x00'
    session = b'\x00\x00\x00\x00'
    sequence = b'\x00\x00\x00\x00'
    msg_id = b'\x00\x00\xe8\x03' 
    length = struct.pack('<I', len(payload_bytes))
    
    pacote = head + session + sequence + msg_id + length + payload_bytes
    
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(5)
        s.connect((IP_CAMERA, PORTA))
        s.send(pacote)
        
        # Recebe resposta (20 bytes header + JSON)
        data = s.recv(2048)
        s.close()
        
        if data:
            # Pula o cabeçalho de 20 bytes e lê o JSON
            resp = data[20:].decode('utf-8', errors='ignore')
            print("\n[+] Resposta da Câmera:")
            print(resp)
            
            if '"Ret":100' in resp:
                print("\n" + "="*40)
                print("HACKED: ACESSO TOTAL CONFIRMADO!")
                print("A câmera aceitou suas credenciais.")
                print("="*40)
            else:
                print("\n[-] Senha recusada (Ret diferente de 100).")
        else:
            print("[-] Sem resposta de dados.")

    except Exception as e:
        print(f"[-] Erro: {e}")

if __name__ == "__main__":
    autenticar()
