# Capturas e Evidências Técnicas (Versão Pública Sanitizada)

Para respeitar a **Lei Geral de Proteção de Dados (LGPD — Lei nº 13.709/2018)**, a privacidade de redes vizinhas e os princípios de **Divulgação Responsável (*Responsible Disclosure*)**, os arquivos binários brutos de captura (`.pcapng`, `.mitm`, `filtered_flows` e fluxos `.h264`) **foram removidos da árvore pública** deste repositório.

## O que foi removido / ofuscado e por quê?

1. **Dumps brutos do Mitmproxy (`.mitm` / `filtered_flows`):** Continham *JSON Web Tokens* (`JWT` / `Authorization`), *tokens* de sessão P2P/WebRTC, identificadores únicos de conta, número de série (*Cloud ID*) real da câmera e endereço de e-mail pessoal utilizado nos testes.
2. **Capturas de pacotes Wireshark (`.pcapng`):** Continham quadros de autenticação em texto claro da bancada local, endereços MAC reais dos dispositivos domésticos e segmentos multimídia internos.
3. **Capturas 802.11 (`Aircrack-ng` / `Nmap`):** Todos os endereços físicos (**MAC / BSSID**) e nomes de redes Wi-Fi próximas (**ESSIDs**) foram substituídos por identificadores fictícios de laboratório (ex.: `AA:BB:CC:DD:EE:01`, `REDE_ALVO_LAB`, `VIZINHO_WIFI_01`), impedindo geolocalização física via bases públicas como *WiGLE*.

## Evidências Mantidas Nesta Pasta

- [`Nmap/scan_nmap.txt`](./Nmap/scan_nmap.txt): Resultado real da varredura das 65.535 portas TCP (com endereço MAC anonimizado), demonstrando a exposição exclusiva da porta `34567/tcp`.
- [`Wireshark/tabela_IPs_Preenchida.csv`](./Wireshark/tabela_IPs_Preenchida.csv) e [`Wireshark/ip_nuvem.csv`](./Wireshark/ip_nuvem.csv): Mapeamento OSINT dos blocos IP públicos de infraestrutura em nuvem contactados pela câmera (*Cloud Reliance*).
- [`Mitmproxy/fluxos_api_sanitizados.md`](./Mitmproxy/fluxos_api_sanitizados.md): Reconstrução fiel da estrutura dos *payloads* HTTP/JSON auditados, com credenciais, chaves e *tokens* devidamente tarjados (`<REDACTED>`).
- [`Aricrack-ng/dumpng`](./Aricrack-ng/dumpng) e [`Aricrack-ng/deauth`](./Aricrack-ng/deauth): Registros do teste de disponibilidade na camada de enlace IEEE 802.11 com BSSIDs e ESSIDs anonimizados.
