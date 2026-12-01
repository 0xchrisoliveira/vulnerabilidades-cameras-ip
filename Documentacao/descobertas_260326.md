# Relatório Técnico: Análise Dinâmica e Vulnerabilidades Arquiteturais em Câmeras IoT de Baixo Custo (Ecossistema Xiongmai/iCSee)

**Pesquisador:** Chris
**Data:** 26 de Março de 2026
**Alvo da Análise:** Câmera IP Genérica (Firmware Xiongmai / App iCSee)

---

## Resumo (Abstract)
A proliferação de dispositivos de Internet das Coisas (IoT) de baixo custo introduziu novos vetores de ataque em redes domésticas e corporativas. Este relatório detalha a análise dinâmica de rede e de tráfego de uma câmera IP genérica operando sob o ecossistema Xiongmai (aplicativo iCSee). Utilizando técnicas de *Man-in-the-Middle* (MitM) e *SSL Unpinning* via injeção *systemless* de certificados, foi possível descriptografar o tráfego TLS da aplicação (RESCORLA, 2008). Os resultados revelaram falhas críticas de design, incluindo a exposição de chaves administrativas de armazenamento em nuvem (Huawei Cloud OSS), vazamento de Informações Pessoalmente Identificáveis (PII) para redes de publicidade e potenciais vulnerabilidades de autorização (BOLA/IDOR) na geração de tokens de WebRTC.

---

## 1. Introdução e Contextualização
A segurança em dispositivos IoT frequentemente sofre com o paradigma do "time-to-market", onde funcionalidades e o baixo custo de produção sobrepõem os requisitos essenciais de segurança (ANTONAKAKIS et al., 2017). Fabricantes OEM (*Original Equipment Manufacturers*), como a Hangzhou Xiongmai Technology, fornecem as placas de circuito e o software base (firmware e infraestrutura de nuvem) para milhares de marcas "brancas" ao redor do mundo, criando pontos únicos de falha em escala global (KREBS, 2016). 

O objetivo desta pesquisa foi investigar a real superfície de ataque de um destes dispositivos operando em uma rede local (LAN), mapeando sua dependência de infraestrutura externa (*Cloud Reliance*) e o tratamento de dados sensíveis pelo aplicativo cliente (iCSee).

## 2. Metodologia e Configuração do Laboratório

A metodologia desta pesquisa baseou-se em Análise Dinâmica de Tráfego, dividida em quatro fases operacionais:

### 2.1. Reconhecimento de Superfície e Teste de Isolamento
A análise iniciou-se com o escaneamento de portas no IP local da câmera (`192.168.0.101`), revelando apenas a porta **34567/tcp** aberta (associada ao protocolo proprietário *NetSurveillance*). Testes de simulação de queda de internet comprovaram que a câmera não possui suporte real a comunicação P2P isolada na LAN; o aplicativo perdeu acesso ao feed de vídeo assim que a rota para o *Gateway* de internet foi cortada, evidenciando total dependência de infraestrutura em nuvem.

### 2.2. Interceptação de Tráfego (ARP Spoofing)
Para capturar os pacotes de saída (WAN) sem interferir na topologia física da rede, o sistema atacante (Linux) foi posicionado como intermediário lógico utilizando a técnica de Envenenamento ARP (*ARP Spoofing*). O fluxo foi direcionado para a interface de captura e filtrado para isolar a comunicação com IPs públicos.

### 2.3. Levantamento de Inteligência (OSINT)
O mapeamento de destinos revelou comunicação constante com múltiplas infraestruturas em nuvem:
*   **114.114.114.114 (114DNS, China):** Resolução de DNS *hardcoded*, ignorando as configurações de rede local.
*   **40.119.6.228 (Microsoft Azure, EUA):** Protocolo NTP para sincronização de tempo.
*   **184.72.40.70 / 52.9.247.212 (Amazon AWS, EUA):** Servidores primários de API e autenticação.
*   **Blocos 110.238.98.x (Huawei Cloud, Brasil):** Nós de *Relay* para o túnel de streaming de vídeo.

### 2.4. Descriptografia TLS via SSL Unpinning
Para auditar a camada de aplicação (HTTPS), configurou-se um proxy reverso MitM. Devido às proteções nativas do Android 7.0+, que impedem aplicativos de confiarem em certificados de usuário, utilizou-se um dispositivo com privilégios de administrador (*root*). A injeção do certificado CA do proxy foi realizada diretamente na partição raiz (`/system/etc/security/cacerts/`) utilizando o módulo *MagiskTrustUserCerts*, garantindo uma interceptação *systemless* e transparente.

---

## 3. Resultados e Mapeamento de Vulnerabilidades

A análise do tráfego descriptografado revelou violações severas das diretrizes de segurança estabelecidas pelos guias *OWASP API Security Top 10* (OWASP, 2023) e *OWASP IoT Top 10* (OWASP, 2018).

### 3.1. Exposição de Credenciais de Nuvem em Texto Claro (Risco Crítico)
**Referência:** API2:2023 - Broken Authentication (OWASP, 2023) / IoT-2 - Insecure Network Services (OWASP, 2018).
**Endpoint Identificado:** `caps.jftechws.com`

Ao solicitar as capacidades do "Cloud Disk" do dispositivo, o servidor retornou um payload JSON delegando credenciais de longo prazo diretamente ao cliente, expondo chaves administrativas da infraestrutura Huawei Cloud (OSS):
*   `BucketName`: oss-us-cloud-disk-01
*   `DomainName`: oss-us-cloud-disk-01.oss-us-west-1.myhuaweicloud.com
*   `AccessKey`: <REDACTED_HUAWEI_OSS_ACCESS_KEY>
*   `SecretKey`: <REDACTED_HUAWEI_OSS_SECRET_KEY>

A arquitetura falha gravemente ao não utilizar *Pre-Signed URLs* geradas no *backend*. A posse dessas chaves compromete a segurança estrutural, permitindo potencialmente a exfiltração de dados de outras câmeras que compartilhem o mesmo *bucket*.

### 3.2. Vazamento Inseguro de PII para Redes de Terceiros (Risco Alto)
**Referência:** API3:2023 - Broken Object Property Level Authorization (OWASP, 2023).
**Endpoint Identificado:** `promotion-en.xmeye.net`

Durante a inicialização, o aplicativo transmite o endereço de e-mail do usuário (ex: `usuario@exemplo.com`) em texto claro dentro do payload JSON para um domínio paralelo destinado a campanhas publicitárias. A prática caracteriza coleta excessiva e compartilhamento inseguro de Informações Pessoalmente Identificáveis (PII).

### 3.3. Indícios de Broken Object Level Authorization - BOLA/IDOR (Risco Alto)
**Referência:** API1:2023 - Broken Object Level Authorization (OWASP, 2023).
**Endpoint Identificado:** `api-sa.jftechws.com/gwp/v3/rtc/device/token`

O mecanismo de geração de *tokens* para o túnel WebRTC baseia-se no envio do *Serial Number* (SN) do dispositivo. Este comportamento levanta a hipótese crítica de IDOR (*Insecure Direct Object Reference*). Caso a API não valide a relação de propriedade entre o token de sessão do usuário e o SN requisitado, permite-se o acesso indevido a fluxos de vídeo mediante ataques de enumeração.

### 3.4. Exposição Agressiva de Metadados Comportamentais
**Endpoint Identificado:** `.../getDeviceAlarmList/...`

A API retorna grandes objetos JSON (aprox. 35KB) contendo os registros históricos absolutos de detecção de movimento (`VideoMotion`), vinculando horários exatos a arquivos fotográficos na nuvem. Em conjunto com as vulnerabilidades supracitadas, a exposição destes dados facilita o mapeamento preciso das rotinas físicas do ambiente monitorado por atacantes.

---

## 4. Conclusão Parcial
A análise demonstra que o ecossistema avaliado adota o princípio de "Segurança por Obscuridade" e confia excessivamente nos controles do lado do cliente. A falta de isolamento arquitetural resulta na delegação de segredos críticos da nuvem para os dispositivos dos usuários finais, representando um risco iminente de exfiltração de dados e invasão de privacidade. O próximo estágio da pesquisa consistirá na validação prática (Prova de Conceito) da extensão do acesso permitido pelas chaves do *Bucket* OSS vazadas.

---

## 5. Referências

ANTONAKAKIS, M. et al. Understanding the Mirai Botnet. In: **Proceedings of the 26th USENIX Security Symposium**. Vancouver: USENIX Association, 2017. p. 1093-1110.

KREBS, B. Who Makes the IoT Things Under Attack? **Krebs on Security**, 2016. Disponível em: <https://krebsonsecurity.com/2016/10/who-makes-the-iot-things-under-attack/>. Acesso em: 26 mar. 2026.

OWASP. **OWASP API Security Top 10**. Open Worldwide Application Security Project, 2023. Disponível em: <https://owasp.org/API-Security/>. Acesso em: 26 mar. 2026.

OWASP. **OWASP Internet of Things (IoT) Top 10 Vulnerabilities**. Open Worldwide Application Security Project, 2018. Disponível em: <https://owasp.org/www-project-internet-of-things/>. Acesso em: 26 mar. 2026.

RESCORLA, E. **The Transport Layer Security (TLS) Protocol Version 1.2**. RFC 5246, Internet Engineering Task Force (IETF), ago. 2008. Disponível em: <https://datatracker.ietf.org/doc/html/rfc5246>. Acesso em: 26 mar. 2026.