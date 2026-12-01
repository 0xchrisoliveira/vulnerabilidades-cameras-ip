# usado juntamente com o MITMProxy no Kali para controlar fluxo TCP puro

from mitmproxy import tcp

def tcp_message(flow: tcp.TCPFlow):
    # Pega a última mensagem enviada no fluxo
    message = flow.messages[-1]
    
    # Identifica a direção do tráfego
    if message.from_client:
        direcao = "[App -> Câmera]"
    else:
        direcao = "[Câmera -> App]"
    
    # Extrai o conteúdo bruto em hexadecimal
    payload_hex = message.content.hex()
    
    # Imprime no log do mitmproxy (limitando a 100 caracteres para não poluir a tela)
    print(f"{direcao} {len(message.content)} bytes | Hex: {payload_hex[:100]}...")