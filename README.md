# Análise de Vulnerabilidades em Câmeras IP Domésticas

Pesquisa experimental de 12 meses sobre segurança, privacidade e disponibilidade de câmeras IP residenciais, desenvolvida no **IFSULDEMINAS — Campus Inconfidentes** (Edital NIPE nº 37/2025) por **Christopher Ribeiro Paiva Oliveira** sob orientação do **Prof. Helder Luiz Palmieri Caldas**.

O trabalho auditou inicialmente uma câmera OEM *white-label* de baixo custo (**ecossistema Hangzhou Xiongmai / app iCSee**, protocolo proprietário *Sofia/DVRIP* na porta `34567/tcp`), avançou para a interceptação da API em nuvem via *SSL Unpinning* e, na etapa final, comparou a resiliência de enlace Wi-Fi (**IEEE 802.11**) contra um modelo **Tier-1 com mTLS ponta a ponta (TP-Link)**.

---

## Principais Achados

### 1. Rede Local (LAN) — Protocolo Sofia / DVRIP (`34567/tcp`)
- **Superfície fechada a padrões abertos:** das 65.535 portas TCP varridas, apenas `34567/tcp` responde. Não há HTTP (`80`), RTSP (`554`) nem ONVIF (`3702/udp`), forçando o uso do aplicativo iCSee ou do cliente Windows **VMS**.
- **Credenciais e vídeo sem criptografia:** na comunicação LAN com o VMS, o pacote de login JSON (`EncryptType: NONE`), o `SessionID` e os quadros brutos de vídeo **H.264** (`OPMonitor`) trafegam em texto claro sobre TCP, permitindo captura de credenciais, sequestro de sessão e gravação direta do fluxo de vídeo.

### 2. Nuvem e API Mobile (Xiongmai / iCSee)
- **Dependência estrita de nuvem (*Cloud Reliance*) e CGNAT:** sem rota WAN no roteador, o aplicativo móvel perde o acesso à câmera mesmo estando no mesmo Wi-Fi. Para contornar o CGNAT dos provedores sem depender de UPnP, o firmware mantém túneis UDP reversos constantes com servidores de *relay* e utiliza DNS *hardcoded* (`114.114.114.114`).
- **Chaves de armazenamento no cliente (`OWASP API2:2023`):** o endpoint `caps.jftechws.com` retorna `AccessKey` e `SecretKey` estáticas da **Huawei Cloud OSS** diretamente no JSON entregue ao app, em vez de emitir *Pre-Signed URLs*. A verificação de DNS do bucket apontou `NXDOMAIN`, indicando credenciais legadas / *mock data* mantidos em produção.
- **Vazamento de PII e rotina doméstica (`OWASP API3:2023`):** no login, o app envia o e-mail do usuário em texto claro para um domínio de publicidade (`promotion-en.xmeye.net`). Além disso, `getDeviceAlarmList` retorna lotes (~35 KB) de registros históricos `VideoMotion` com horários exatos, viabilizando análise de padrões de vida (*Pattern of Life*).
- **Superfície de enumeração no WebRTC (`OWASP API1:2023`):** a solicitação de tokens de túnel em `/gwp/v3/rtc/device/token` apoia-se no `SerialNumber` do equipamento, exigindo validação rigorosa de vínculo entre sessão e dispositivo no backend para evitar *BOLA/IDOR*.

### 3. Camada de Enlace (IEEE 802.11) — O Achado Central
Em redes **WPA2-PSK sem IEEE 802.11w**, quadros de gerenciamento (`Beacon`, `Association`, `Deauthentication`) não possuem autenticação criptográfica. Um atacante próximo, **sem conhecer a senha do Wi-Fi**, forja o MAC do roteador e derruba continuamente a câmera — interrompendo tanto a gravação em nuvem quanto o RTSP local, **mesmo no modelo Tier-1 protegido por mTLS**.

| Critério | Baixo Custo (Xiongmai OEM) | Tier-1 (TP-Link, mTLS) |
| :--- | :--- | :--- |
| Criptografia na LAN | Ausente (`34567/tcp` em texto claro) | Forte (mTLS ponta a ponta) |
| Exposição na API / Nuvem | Vazamento de PII e chaves no JSON | Isolada |
| `DeAuth` em **WPA2 sem PMF** | **Vulnerável** (queda imediata) | **Vulnerável** (queda imediata) |
| `DeAuth` em **WPA3-SAE com 802.11w (PMF)** | **Mitigada** (100% estável) | **Mitigada** (100% estável) |

> **Conclusão prática:** a disponibilidade de qualquer câmera Wi-Fi doméstica depende antes do suporte a **IEEE 802.11w (PMF)** no roteador (obrigatório no **WPA3 / Wi-Fi 6**) do que do preço ou da criptografia de aplicação da câmera.

---

## Stack Utilizada

| Camada | Ferramentas, Tecnologias e Padrões |
| :--- | :--- |
| **Hardware de Bancada** | Câmera IP OEM (Xiongmai / iCSee), Câmera IP Tier-1 (TP-Link mTLS), Roteador SOHO (WPA2-PSK e WPA3-SAE), Notebook Lenovo ThinkPad E14, Smartphone Android (Root) |
| **Sistemas Operacionais** | Kali Linux (auditoria de rede e rádio 802.11), Windows 10 (execução do cliente proprietário VMS) |
| **Reconhecimento & Tráfego** | `nmap`, `wireshark`, `tshark`, `tcpdump`, `dsniff` (`arpspoof`), `iptables`, `dig` |
| **Interceptação TLS & Mobile** | `mitmproxy` (proxy transparente HTTP/TCP), **Magisk** + `MagiskTrustUserCerts` (injeção *systemless* de CA em `/system/etc/security/cacerts/`), `adb` |
| **Auditoria Wireless (L2)** | Suíte **Aircrack-ng** (`airmon-ng`, `airodump-ng`, `aireplay-ng`) em modo monitor |
| **Linguagem & Bibliotecas** | **Python 3** (`socket`, `struct`, `json`, `hashlib`, `re`, `boto3` / `botocore`, API de scripts do `mitmproxy`) |
| **Análise Multimídia** | `ffmpeg` / `ffplay` e **VLC** (inspeção e reprodução de fluxos brutos `.h264`) |
| **Frameworks & Normas** | OWASP API Security Top 10 (2023), OWASP IoT Top 10, IEEE Std 802.11-2020 (`802.11w` / PMF), WPA3 Specification, RFC 5246 (TLS 1.2) |

---

## Estrutura do Repositório

```text
├── Capturas_e_Evidencias/
│   ├── Aricrack-ng/          # Logs anonimizados de mapeamento 802.11 e testes de DeAuth
│   ├── Mitmproxy/            # Reconstrução sanitizada dos fluxos HTTP/JSON da API em nuvem
│   ├── Nmap/                 # Resultado da varredura completa das 65.535 portas TCP
│   └── Wireshark/            # Tabelas OSINT de IPs e provedores de nuvem contactados
├── Documentacao/             # Diários de laboratório, notas técnicas e guia de setup MitM
├── Ferramentas/              # Instruções de instalação das ferramentas utilizadas
├── Referencias_Bibliograficas/ # Normas técnicas e artigos de referência
├── Relatorios_Finais/
│   ├── Relatorio_Tecnico_FINAL_Vulnerabilidades_Cameras_IP_V2.pdf
│   ├── RelatorioTecnicoParcial.pdf
│   └── Guia_Boas_Praticas_Cameras_IP.pdf
├── Scripts/
│   ├── exploit.py            # Diagnóstico de conexão TCP na porta 34567
│   ├── mitmproxy.py          # Addon Python para inspeção de tráfego TCP bruto no mitmproxy
│   ├── poc_cloud_exploit.py  # Validação ética de permissões no bucket OSS (boto3)
│   └── Arquivo/              # Scripts de laboratório para protocolo binário Sofia e captura H.264
└── SECURITY.md               # Política de sanitização (LGPD) e divulgação responsável
```

---

## Uso dos Scripts de Laboratório

Credenciais de bancada e chaves capturadas não estão fixas no código. Para executar os scripts em ambiente próprio de teste autorizado, defina as variáveis de ambiente correspondentes:

```bash
export CAM_USER="admin"
export CAM_PASS="sua_senha_de_teste"
export OSS_ACCESS_KEY="chave_de_teste"
export OSS_SECRET_KEY="segredo_de_teste"

python3 Scripts/exploit.py
```

---

## Privacidade e Uso Ético

Todos os *tokens* de sessão (`JWT` / `WebRTC`), chaves capturadas, números de série (*Cloud ID*), endereços MAC/BSSID e dados pessoais foram suprimidos ou anonimizados antes da publicação — detalhes em [`SECURITY.md`](./SECURITY.md). Material disponibilizado exclusivamente para pesquisa acadêmica, ensino de redes e defesa de ambientes domésticos.
