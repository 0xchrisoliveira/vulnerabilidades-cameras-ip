import socket
import struct
import binascii

#Configuracoes
IP_CAMERA="192.168.0.101"
PORTA= 34567

def teste_conexao():
 print(f"[*] Tentando conecctar em {IP_CAMERA}:{PORTA}...")

 try:
  #Cria o soket TCP
  s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
  s.settimeout(5)
  s.connect((IP_CAMERA, PORTA))
  print("[*] Conexao TCP estabelecida!")


  #MONTAGEM DO MAGIC PACKET (Protocolo Sofia/XM)
  #Estrutura basica de um pacote de solicitacao de login
  #Head: 0xff
  #Reserved: 0x00
  #SessionID: 0x00000000
  #Sequence: 0x00000000
  #Total_Size: 0x000009cc (Exemplo)
  #Message_ID: 0x000003e8 (Login Request = 1000)

  payload_hex = "00000000000000000000000000000000000001000000000000000000"
  packet = binascii.unhexlify(payload_hex)

  print(f"[*] Enviando payload de teste ({len(packet)} bytes)...")
  s.send(packet)

  #Escuta a resposta
  response = s.recv(1024)

  if response:
   print(f"Resposta recebida! (len{response}) bytes)")
   print(f"Hex: {binascii.hexlify(response)}")
   print("-" * 30)
   print("CONCLUSAO: A camera fala o protocolo proprietario binario")
  else:
   print("[-] Conexao fechada sem reposta de dados")

  s.close()

 except Exception as e:
  print(f"[-] Erro: {e}")

if __name__ == "__main__":
 teste_conexao()
