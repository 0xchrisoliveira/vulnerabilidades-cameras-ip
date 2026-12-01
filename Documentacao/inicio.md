# Começam os testes em rede local propriamente configurada | 25/11/2025

Foi criada uma rede isolada contendo apenas os equipamentos abaixo e sem qualquer conexão com a internet afim de explorar as vulnerabilidades da câmera em rede local.

## Equipamentos usados:
- Roteador doméstico Multilaser RE163V
- Notebook Lenovo Thinkpad E14 RB20 (SO Kali Linux)
- Câmera IP modelo genérico (App: IcSee | MAC: AA:BB:CC:00:11:22 | Homologação: 101792214414)
- Apple iPhone 12 (Para rodar o app IcSee futuramente)

## 1º Passo: Mapear as portas abertas da câmera

Foi usado o comando abaixo para realizar um primeiro scan das portas TCP e UDP abertas na comunicação da câmera:
``` bash
sudo nmap -n -Pn -sV -sC -p- -T4 192.168.0.102
```
<b>Onde:</b>

- -p-: Escaneia todas as 65.535 portas (não apenas as 1000 mais comuns).

- -sV: Tenta determinar a versão do serviço rodando na porta (ex: descobre que a porta 80 é um servidor web "Boa/0.94").

- -sC: Roda scripts padrões para tentar encontrar vulnerabilidades óbvias ou informações extras (como métodos HTTP permitidos).

O resultado retornado pelo comando foi:
``` bash
Starting Nmap 7.95 ( https://nmap.org ) at 2025-11-25 16:17 UTC
Nmap scan report for 192.168.0.102
Host is up (0.016s latency).
Not shown: 65534 closed tcp ports (reset)
PORT      STATE SERVICE      VERSION
34567/tcp open  dhanalakshmi?
MAC Address: AA:BB:CC:00:11:22 (Unknown)

Service detection performed. Please report any incorrect results at     https://nmap.org/submit/ .
Nmap done: 1 IP address (1 host up) scanned in 197.54 seconds
```

Com isso, mais uma vez é mostrado apenas uma única porta aberta, <b>34567</b>.

## 2º Passo: Escuta de Tráfego de Transmissão (Wireshark)

Como não tem nenhum dispositivo conectado para controlar a câmera, ela pode estar silenciosa ou disparando pacotes na rede na tentativa de ser encontrada. Nesse caso, usa-se o Wireshark para filtrar a comunicação da câmera na rede através de filtros de protocolos.

Filtro usado:
``` bash
udp.port == 3702 or udp.port == 1900 or udp.port == 5353
```

<b>Onde:</b>

- Porta 3702 (WS-Discovery/ONVIF): Se a câmera enviar pacotes aqui, ela suporta ONVIF (padrão aberto). Dentro do pacote, muitas vezes existe o endereço do vídeo (XAddr).

- Porta 1900 (SSDP/UPnP): A câmera pode estar anunciando sua presença para dispositivos Windows/Roteadores.

- Porta 5353 (mDNS): Protocolo Bonjour/ZeroConf.


O filtro não surtiu efeito, logo não retornou nenhum resultado, embora seja possível ver comunicação da câmera na rede através do protocolo TCP quando se usa o filtro ```ip.addr == 192.168.0.102```

## 3º Passo: "Banner Grabbing" e Interação Direta (Netcat)

Com o resultado obtido pelo scan realizado com o Nmap, agora é hora de tentar "conversar" com a câmera através dessa porta aberta usando o Netcat através do comando ``` nc -v 192.168.0.102 34567 ```.

O resultado obtido foi:
```bash
192.168.0.102: inverse host lookup failed: Host name lookup failure
(UNKNOWN) [192.168.0.102] 34567 (?) open
```

## 4º Passo: Força bruta


---

Foi descoberto que a porta 34567 é tipicamente usada para o acesso via SDK ou API em equipamentos associados ao protocolo "Sofia", também conhecido como protocolo NETSurveillance ou protocolo XM, que é usado por dispositivos da fabricante Xiongmai. Isso é confirmado atráves do material do CFTV Brasil Clube, site dedicado a equipamentos de vigilância e CFTV no Brasil. Esse protocolo não é documentado publicamente, mas foi alvo de engenharia reversa por entusiastas e especialistas da área. Equipamentos com essa porta utilizam o protocolo proprietário XM, o qual está relacionado a soluções de vigilância da Xiongmai e produtos compatíveis como o Xmeye.
Algo que reforça esse argumento é o fato de ao acessar o site do app para controlar a câmera é possível, dentre as opções de controle da câmera, acessar uma página web com o domínio https://www.xmeye.net/index para controlar e visualizar a imagem da câmera apenas inserindo as credenciais de acesso.
No site (fonte 3) é possível clicar em um botão intitulado "Download WEB" no canto superior direito, que baixa uma aplicação chamada "Active.exe". Ao executar a aplicação e mudar o idioma da instalação para inglês, é exibida a mensagem:
```
Welcome

Welcome to the installer for NetSurveillance .

It is strongly recommended that you exit all Windows programs before continuing with this installation.

If you have any other programs running, please click Cancel, close the programs, and run this setup again.

Otherwise, click Next to continue.
```
Isso reforça mais uma vez a veracidade do documento disponibilizado pelo CFTV Brasil Clube onde aponta a porta 34567 como associada ao protocolo "Sofia", também conhecido como protocolo NETSurveillance.


Durante a pesquisa sobre o protocolo "Sofia", encontrei um repositório no GitHub para facilitar o acesso ao protocolo através de uma biblioteca python. O repositório também conta com os códigos de resposta retornados pela câmera em cada situação.

# Fontes

1. Porta 34567 associada ao protocolo Sofia (https://www.cftvbrasilclube.com.br/wp-content/uploads/2020/06/Portas_de_comunica%C3%A7%C3%A3o.pdf). Acessado em: 25 de novembro de 2025 às 16:59.
2. Site para download do software para windows (https://icseeapp.com/icsee-for-pc/). Acessado em: 25 de novembro de 2025 às 17:04.
3. Site para ter acesso e controle da câmera (https://www.xmeye.net/index). Acessado em 25 de novembro de 2025 às 17:05.
4. Biblioteca python para acesso a câmeras que usam o protocolo "Sofia". (https://github.com/sofia-netsurv/python-netsurv). Acessado em 25 de novembro às 17:31.
