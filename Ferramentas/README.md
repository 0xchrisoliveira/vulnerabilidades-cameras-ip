# Ferramentas de Laboratório

Por boas práticas de segurança e versionamento em repositórios públicos, executáveis binários de terceiros (`mitmproxy.exe`, `mitmdump.exe`, `mitmweb.exe`) não são distribuídos diretamente via Git.

## Instalação Oficial das Ferramentas Utilizadas

- **Mitmproxy (v10+):** <https://mitmproxy.org/> (`winget install mitmproxy.mitmproxy` no Windows ou `sudo apt install mitmproxy` no Kali/Debian)
- **Nmap (v7.95+):** <https://nmap.org/> (`sudo apt install nmap`)
- **Wireshark / TShark:** <https://www.wireshark.org/> (`sudo apt install wireshark tshark`)
- **Aircrack-ng Suite:** <https://www.aircrack-ng.org/> (`sudo apt install aircrack-ng`)
- **Python 3 + Boto3:** `pip install boto3 mitmproxy`
