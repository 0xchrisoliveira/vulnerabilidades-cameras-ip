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
ARQUIVO_SAIDA = "video_hackeado.h264"
TEMPO_GRAVACAO = 20 # Segundos

# --- CONSTANTES ---
HEAD_MAGIC = b'\xff\x00\x00\x00'
MSG_LOGIN = 1000      # 0x03E8
MSG_MONITOR = 1420    # 0x058C

def make_packet(msg_id_int, payload_dict, session_id_int=0):
    """
    Cria o pacote binário com a estrutura EXATA que funcionou no login.
    """
    # 1. Prepara Payload JSON
    json_str = json.dumps(payload_dict).replace(" ", "")
    payload = json_str.encode('utf-8')
    
    # 2. Prepara Header (20 bytes)
    # Session ID (4 bytes) - Padrão Little Endian (ex: 02 00 00 00)
    session = struct.pack('<I', session_id_int)
    
    # Sequence (4 bytes)
    sequence = b'\x00\x00\x00\x00'
    
    # Message ID (4 bytes) - O PULO DO GATO
    # A câmera exige o formato: 00 00 [Byte Baixo] [Byte Alto]
    # Ex: 1000 (0x03E8) vira 00 00 E8 03
    msg_id_bytes = b'\x00\x00' + struct.pack('<H', msg_id_int)
    
    # Length (4 bytes) - Padrão Little Endian
    length = struct.pack('<I', len(payload))
    
    header = HEAD_MAGIC + session + sequence + msg_id_bytes + length
    return header + payload

def extrair_session_id(json_resp):
    try:
        data = json.loads(json_resp)
        # O ID pode vir como hex "0x..." ou int
        val = data.get("SessionID", "0")
        if isinstance(val, str) and val.startswith("0x"):
            return int(val, 16)
        return int(val)
    except:
        return 0

def iniciar_captura():
    print(f"[*] Conectando em {IP_CAMERA}:{PORTA}...")
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(5)
    
    try:
        s.connect((IP_CAMERA, PORTA))
        
        # --- 1. LOGIN ---
        print("[*] Enviando Login (Formato Corrigido)...")
        login_payload = {
            "EncryptType": "MD5", "LoginType": "TreeView", 
            "PassWord": SENHA, "UserName": USUARIO, 
            "Name": "Login", "SessionID": "0x00000000"
        }
        # Session 0 no login
        packet = make_packet(MSG_LOGIN, login_payload, 0)
        s.send(packet)
        
        resp = s.recv(2048)
        
        # Pula header de 20 bytes e decodifica JSON
        if len(resp) > 20:
            resp_json = resp[20:].decode('utf-8', errors='ignore')
        else:
            print("[-] Resposta inválida ou vazia.")
            return

        if '"Ret":100' not in resp_json:
            print(f"[-] Erro no login! Resposta: {resp_json}")
            return

        session_id_int = extrair_session_id(resp_json)
        print(f"[+] Login OK! SessionID capturada: {hex(session_id_int)}")

        # --- 2. START MONITOR (Pedir o Vídeo) ---
        print("[*] Solicitando stream de vídeo...")
        monitor_payload = {
            "Name": "OPMonitor",
            "SessionID": f"0x{session_id_int:08X}",
            "OPMonitor": {
                "Action": "Start", 
                "Channel": 0, 
                "CombineSwitch": 0, 
                "StreamType": "Main", 
                "TransCom": 0
            }
        }
        
        # Envia comando 1420 (Monitor) com o SessionID no cabeçalho
        packet_video = make_packet(MSG_MONITOR, monitor_payload, session_id_int)
        s.send(packet_video)
        
        # --- 3. LOOP DE GRAVAÇÃO ---
        print(f"[*] Gravando vídeo bruto para '{ARQUIVO_SAIDA}'...")
        
        with open(ARQUIVO_SAIDA, 'wb') as f:
            start_time = time.time()
            bytes_totais = 0
            pacotes_lidos = 0
            
            s.settimeout(2)
            
            while (time.time() - start_time) < TEMPO_GRAVACAO:
                try:
                    # Lê cabeçalho (20 bytes)
                    head = s.recv(20)
                    if not head: break
                    
                    # Verifica assinatura mágica (0xFF 00)
                    if head.startswith(b'\xff\x00'):
                        # Extrai tamanho do payload (últimos 4 bytes)
                        payload_len = struct.unpack('<I', head[16:20])[0]
                        
                        # Lê o payload do vídeo
                        payload = b''
                        while len(payload) < payload_len:
                            chunk = s.recv(payload_len - len(payload))
                            if not chunk: break
                            payload += chunk
                        
                        # Salva apenas o payload (vídeo H.264)
                        f.write(payload)
                        bytes_totais += len(payload)
                        pacotes_lidos += 1
                        print(f"\r    Pacotes: {pacotes_lidos} | Tamanho: {bytes_totais/1024:.1f} KB", end='')
                    else:
                        # Se perder sincronia, lê 1 byte
                        s.recv(1)
                        
                except socket.timeout:
                    continue
                except KeyboardInterrupt:
                    break

        print(f"\n\n[+] Sucesso! Arquivo salvo: {ARQUIVO_SAIDA}")
        print("[DICA] Abra com VLC ou execute: ffplay -f h264 {ARQUIVO_SAIDA}")

    except Exception as e:
        print(f"\n[-] Erro fatal: {e}")
    finally:
        s.close()

if __name__ == "__main__":
    iniciar_captura()
