import os
import socket
import struct
import json
import time
import re

# --- CONFIGURAÇÕES ---
IP_CAMERA = "192.168.0.100"
PORTA = 34567
USUARIO = os.getenv("CAM_USER", "<REDACTED_CAMERA_USER>")
SENHA = os.getenv("CAM_PASS", "<REDACTED_CAMERA_PASSWORD>")
ARQUIVO_SAIDA = "video_hackeado.h264"
TEMPO_GRAVACAO = 15

# --- CONSTANTES ---
HEAD_MAGIC = b'\xff\x00\x00\x00'
MSG_LOGIN = 1000      # 0x03E8
MSG_MONITOR = 1420    # 0x058C

def make_packet(msg_id_int, payload_dict, session_id_int=0):
    # Prepara Payload
    json_str = json.dumps(payload_dict).replace(" ", "")
    payload = json_str.encode('utf-8')
    
    # Session ID no Header (IMPORTANTE: Manter 0 se a câmera for restrita)
    session = struct.pack('<I', session_id_int)
    
    sequence = b'\x00\x00\x00\x00'
    
    # Message ID (Formato: 00 00 + ID Little Endian)
    msg_id_bytes = b'\x00\x00' + struct.pack('<H', msg_id_int)
    
    length = struct.pack('<I', len(payload))
    header = HEAD_MAGIC + session + sequence + msg_id_bytes + length
    return header + payload

def extrair_session_id_regex(texto_resposta):
    match = re.search(r'"SessionID":"(0x[0-9a-fA-F]+)"', texto_resposta)
    if match: return int(match.group(1), 16)
    match_num = re.search(r'"SessionID":(\d+)', texto_resposta)
    if match_num: return int(match_num.group(1))
    return 0

def capturar():
    print(f"[*] Conectando em {IP_CAMERA}:{PORTA}...")
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(5)
    
    try:
        s.connect((IP_CAMERA, PORTA))
        
        # --- 1. LOGIN ---
        print("1. Enviando Login...")
        login_payload = {
            "EncryptType": "MD5", "LoginType": "TreeView", 
            "PassWord": SENHA, "UserName": USUARIO, 
            "Name": "Login", "SessionID": "0x00000000"
        }
        # Login sempre usa Session 0 no header
        s.send(make_packet(MSG_LOGIN, login_payload, 0))
        resp = s.recv(2048)
        
        resp_str = resp[20:].decode('utf-8', errors='ignore')
        print(f"[DEBUG] Resposta Login: {resp_str}")
        
        session_id = extrair_session_id_regex(resp_str)
        if session_id == 0:
            print("[ERRO] SessionID não encontrado. Reinicie a câmera.")
            return
        
        print(f"[SUCESSO] SessionID extraído: {hex(session_id)}")

        # --- 2. START MONITOR ---
        print("\n2. Solicitando Vídeo (CORREÇÃO APLICADA: Header Session 0)...")
        monitor_payload = {
            "Name": "OPMonitor",
            "SessionID": f"0x{session_id:08X}", # SessionID correto no JSON
            "OPMonitor": {
                "Action": "Start", 
                "Channel": 0, 
                "CombineSwitch": 0, 
                "StreamType": "Main", 
                "TransCom": 0
            }
        }
        
        # CORREÇÃO CRÍTICA AQUI:
        # Passamos '0' como terceiro argumento.
        # O SessionID vai no JSON, mas o Header fica zerado para não travar a câmera.
        pkt = make_packet(MSG_MONITOR, monitor_payload, 0)
        s.send(pkt)
        
        # --- 3. GRAVAÇÃO ---
        print(f"[*] Gravando dados para '{ARQUIVO_SAIDA}'...")
        total_bytes = 0
        packets = 0
        
        with open(ARQUIVO_SAIDA, "wb") as f:
            s.settimeout(5) # Aumentei um pouco o timeout
            start = time.time()
            while time.time() - start < TEMPO_GRAVACAO:
                try:
                    head = s.recv(20)
                    if not head: break
                    
                    if head.startswith(b'\xff\x00'):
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
                        s.recv(1)
                except socket.timeout:
                    print("\n[!] Timeout (Sem dados de vídeo).")
                    break

        if total_bytes > 0:
            print(f"\n\n[VITÓRIA] Vídeo capturado: {total_bytes} bytes.")
            print(f"Use: 'ffplay {ARQUIVO_SAIDA}' ou VLC.")
        else:
            print("\n\n[FALHA] Arquivo vazio.")

    except Exception as e:
        print(f"\nErro: {e}")
    finally:
        s.close()

if __name__ == "__main__":
    capturar()
