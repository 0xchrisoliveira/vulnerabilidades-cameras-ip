import os
import socket
import struct
import json
import time
import binascii

# --- CONFIGURAÇÕES ---
IP_CAMERA = "192.168.0.102"
PORTA = 34567
USUARIO = os.getenv("CAM_USER", "<REDACTED_CAMERA_USER>")
SENHA = os.getenv("CAM_PASS", "<REDACTED_CAMERA_PASSWORD>")

# Constantes de Protocolo
HEAD_MAGIC = b'\xff\x00\x00\x00'
MSG_LOGIN = 1000      # 0x03E8
MSG_MONITOR = 1420    # 0x058C

def make_packet(msg_id_int, payload_dict, session_id_int=0):
    json_str = json.dumps(payload_dict).replace(" ", "")
    payload = json_str.encode('utf-8')
    
    # Session ID (Little Endian)
    session = struct.pack('<I', session_id_int)
    sequence = b'\x00\x00\x00\x00'
    
    # Message ID corrigido (00 00 + ID Little Endian)
    msg_id_bytes = b'\x00\x00' + struct.pack('<H', msg_id_int)
    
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

def diagnostico():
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
        s.send(make_packet(MSG_LOGIN, login_payload, 0))
        resp = s.recv(2048)
        
        if len(resp) > 20:
            resp_json = resp[20:].decode('utf-8', errors='ignore')
            if '"Ret":100' in resp_json:
                session_id = extrair_session_id(resp_json)
                print(f"[OK] Login Aceito. SessionID: {hex(session_id)}")
            else:
                print(f"[FALHA] Login recusado: {resp_json}")
                return
        else:
            print("[FALHA] Sem resposta no login.")
            return

        # --- PASSO 2: PEDIR VÍDEO (DEBUG) ---
        print("\n2. Solicitando Stream de Vídeo (Tentativa SUB-STREAM)...")
        # Mudamos StreamType para 'Extra1' (Substream) que é mais leve e compatível
        monitor_payload = {
            "Name": "OPMonitor",
            "SessionID": f"0x{session_id:08X}",
            "OPMonitor": {
                "Action": "Start", 
                "Channel": 0, 
                "CombineSwitch": 0, 
                "StreamType": "Extra1", 
                "TransCom": 0
            }
        }
        
        # Envia o pacote com SessionID no cabeçalho
        pkt = make_packet(MSG_MONITOR, monitor_payload, session_id)
        s.send(pkt)
        
        # --- O PULO DO GATO: LER A RESPOSTA ANTES DE GRAVAR ---
        # A câmera deve responder se aceitou ou não o pedido de vídeo
        print("   Aguardando confirmação da câmera...")
        try:
            resp_video = s.recv(1024)
            print(f"   [DEBUG] Recebido {len(resp_video)} bytes de resposta inicial.")
            
            if len(resp_video) > 20:
                # Tenta ler o que a câmera disse
                try:
                    msg_txt = resp_video[20:].decode('utf-8', errors='ignore')
                    print(f"   [CÂMERA DIZ]: {msg_txt}")
                    
                    if '"Ret":100' in msg_txt:
                        print("\n[SUCESSO] A câmera aceitou iniciar o vídeo!")
                        print("          Os próximos pacotes serão o stream binário H.264.")
                    else:
                        print("\n[ERRO] A câmera recusou o vídeo. Verifique a mensagem acima.")
                        # Se recusou, não adianta tentar gravar
                        return
                except:
                    print("   [INFO] Resposta não é texto (pode ser o vídeo começando direto).")
            
            # Se chegou até aqui, tenta baixar um pouco
            print("\n3. Tentando baixar 50 pacotes de teste...")
            count = 0
            total_bytes = 0
            
            with open("teste_debug.h264", "wb") as f:
                s.settimeout(3)
                while count < 50:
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
                             count += 1
                             print(f"\r   Pacote {count}/50 | Total: {total_bytes} bytes", end='')
                        else:
                             s.recv(1)
                    except socket.timeout:
                        print("\n   [TIMEOUT] Parou de receber dados.")
                        break
            
            if total_bytes > 0:
                print(f"\n\n[VITÓRIA] Arquivo 'teste_debug.h264' gerado com {total_bytes} bytes.")
            else:
                print("\n\n[FRACASSO] Nenhum byte de vídeo capturado.")

        except socket.timeout:
            print("[TIMEOUT] A câmera não respondeu ao comando de Start Monitor.")

    except Exception as e:
        print(f"Erro: {e}")
    finally:
        s.close()

if __name__ == "__main__":
    diagnostico()
