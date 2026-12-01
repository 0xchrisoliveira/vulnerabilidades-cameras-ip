import os
import socket
import struct
import json
import time

# --- CONFIGURAÇÕES ---
IP_CAMERA = "192.168.0.102"
PORTA = 34567
USUARIO = os.getenv("CAM_USER", "<REDACTED_CAMERA_USER>")
SENHA = os.getenv("CAM_PASS", "<REDACTED_CAMERA_PASSWORD>")
ARQUIVO_SAIDA = "video_final.h264"
TEMPO_GRAVACAO = 15  # Segundos

# --- CONSTANTES ---
HEAD_MAGIC = b'\xff\x00\x00\x00'
MSG_LOGIN = 1000      # 0x03E8
MSG_MONITOR = 1420    # 0x058C

def make_packet(msg_id_int, payload_dict, session_id_int=0):
    # Prepara o JSON
    json_str = json.dumps(payload_dict).replace(" ", "")
    payload = json_str.encode('utf-8')
    
    # Session ID (Little Endian)
    session = struct.pack('<I', session_id_int)
    
    # Sequence
    sequence = b'\x00\x00\x00\x00'
    
    # Message ID (Formato específico da sua câmera: 00 00 + ID em Little Endian)
    msg_id_bytes = b'\x00\x00' + struct.pack('<H', msg_id_int)
    
    # Length
    length = struct.pack('<I', len(payload))
    
    header = HEAD_MAGIC + session + sequence + msg_id_bytes + length
    return header + payload

def extrair_session_id(json_resp):
    try:
        data = json.loads(json_resp)
        val = data.get("SessionID", "0")
        if isinstance(val, str) and val.startswith("0x"):
            return int(val, 16)
        return int(val)
    except:
        return 0

def capturar():
    print(f"[*] Conectando em {IP_CAMERA}:{PORTA}...")
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(5)
    
    try:
        s.connect((IP_CAMERA, PORTA))
        
        # --- PASSO 1: LOGIN ---
        print("1. Enviando Login...")
        login_payload = {
            "EncryptType": "MD5", "LoginType": "TreeView", 
            "PassWord": SENHA, "UserName": USUARIO, 
            "Name": "Login", "SessionID": "0x00000000"
        }
        # Envia pacote de login (Session 0)
        s.send(make_packet(MSG_LOGIN, login_payload, 0))
        
        # Recebe resposta
        resp = s.recv(2048)
        
        if len(resp) > 20:
            resp_json = resp[20:].decode('utf-8', errors='ignore')
            print(f"[DEBUG] Resposta Login: {resp_json}")
        else:
            print("[-] Sem resposta válida no login.")
            return
        
        if '"Ret":100' not in resp_json:
            print("[-] Login falhou.")
            return

        session_id = extrair_session_id(resp_json)
        
        if session_id == 0:
            print("\n[!!!] ALERTA CRÍTICO: SessionID veio 0x0.")
            print("      A câmera precisa ser REINICIADA (reboot físico) para funcionar.")
            return
        else:
            print(f"[+] SessionID Válida capturada: {hex(session_id)}")

        # --- PASSO 2: PEDIR VÍDEO (MAIN STREAM) ---
        print("\n2. Pedindo Stream 'Main'...")
        monitor_payload = {
            "Name": "OPMonitor",
            "SessionID": f"0x{session_id:08X}",
            "OPMonitor": {
                "Action": "Start", 
                "Channel": 0, 
                "CombineSwitch": 0, 
                "StreamType": "Main", 
                "TransCom": 0
            }
        }
        
        # Envia pacote de monitoramento usando a SessionID correta no cabeçalho
        s.send(make_packet(MSG_MONITOR, monitor_payload, session_id))
        
        # --- PASSO 3: GRAVAÇÃO ---
        print(f"[*] Gravando para {ARQUIVO_SAIDA}...")
        total_bytes = 0
        packets = 0
        
        with open(ARQUIVO_SAIDA, "wb") as f:
            s.settimeout(3)
            start = time.time()
            
            while time.time() - start < TEMPO_GRAVACAO:
                try:
                    head = s.recv(20)
                    if not head: break
                    
                    if head.startswith(b'\xff\x00'):
                        # Extrai tamanho do payload
                        payload_len = struct.unpack('<I', head[16:20])[0]
                        
                        payload = b''
                        while len(payload) < payload_len:
                            chunk = s.recv(payload_len - len(payload))
                            if not chunk: break
                            payload += chunk
                        
                        f.write(payload)
                        total_bytes += len(payload)
                        packets += 1
                        print(f"\r   Pacotes: {packets} | Bytes: {total_bytes}", end='')
                    else:
                        # Tenta realinhar se perder sincronia
                        s.recv(1)
                        
                except socket.timeout:
                    print("\n[!] Timeout: Fluxo de dados parou.")
                    break

        if total_bytes > 0:
            print(f"\n\n[SUCESSO] Vídeo capturado: {total_bytes} bytes.")
            print(f"Abra o arquivo {ARQUIVO_SAIDA} no VLC.")
        else:
            print("\n\n[FALHA] Arquivo vazio (0 bytes).")

    except Exception as e:
        print(f"Erro: {e}")
    finally:
        s.close()

if __name__ == "__main__":
    capturar()
