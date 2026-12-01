import os
import socket
import struct
import json
import time
import re  # Importando Regex para extração robusta

# --- CONFIGURAÇÕES ---
IP_CAMERA = "192.168.0.102"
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
    json_str = json.dumps(payload_dict).replace(" ", "")
    payload = json_str.encode('utf-8')
    session = struct.pack('<I', session_id_int)
    sequence = b'\x00\x00\x00\x00'
    msg_id_bytes = b'\x00\x00' + struct.pack('<H', msg_id_int)
    length = struct.pack('<I', len(payload))
    header = HEAD_MAGIC + session + sequence + msg_id_bytes + length
    return header + payload

def extrair_session_id_regex(texto_resposta):
    """
    Usa Regex para extrair o SessionID. Muito mais seguro que json.loads
    para respostas de hardware que podem ter formatação estranha.
    """
    # Procura por "SessionID":"0x..."
    match = re.search(r'"SessionID":"(0x[0-9a-fA-F]+)"', texto_resposta)
    if match:
        hex_str = match.group(1)
        return int(hex_str, 16)
    
    # Fallback: Procura por SessionID numérico sem aspas ou hex
    match_num = re.search(r'"SessionID":(\d+)', texto_resposta)
    if match_num:
        return int(match_num.group(1))
        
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
        s.send(make_packet(MSG_LOGIN, login_payload, 0))
        resp = s.recv(2048)
        
        # Decodifica ignorando erros
        resp_str = resp[20:].decode('utf-8', errors='ignore')
        print(f"[DEBUG] Resposta Bruta: {resp_str}")
        
        # Extração via Regex
        session_id = extrair_session_id_regex(resp_str)
        
        if session_id == 0:
            print("[CRÍTICO] Não foi possível extrair SessionID via Regex.")
            print("Verifique se a senha/usuário estão corretos.")
            return
        
        print(f"[SUCESSO] SessionID extraído: {hex(session_id)} (Int: {session_id})")

        # --- 2. START MONITOR ---
        print("\n2. Solicitando Vídeo (Stream Main)...")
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
        
        # Envia pacote com o SessionID no cabeçalho
        pkt = make_packet(MSG_MONITOR, monitor_payload, session_id)
        s.send(pkt)
        
        # --- 3. GRAVAÇÃO ---
        print(f"[*] Gravando dados para '{ARQUIVO_SAIDA}'...")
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
                    print("\n[!] Timeout no fluxo de vídeo.")
                    break

        if total_bytes > 0:
            print(f"\n\n[VITÓRIA] Vídeo capturado com sucesso: {total_bytes} bytes.")
            print(f"Abra o arquivo {ARQUIVO_SAIDA} no VLC.")
        else:
            print("\n\n[FALHA] Arquivo vazio. A câmera aceitou o comando mas não enviou dados.")

    except Exception as e:
        print(f"Erro: {e}")
    finally:
        s.close()

if __name__ == "__main__":
    capturar()
