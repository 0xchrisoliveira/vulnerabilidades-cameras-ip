# Política de Privacidade, Ética e Divulgação Responsável

Este repositório apresenta artefatos acadêmicos derivados do projeto de pesquisa **"Análise de Vulnerabilidades em Câmeras IP de Baixo Custo em Redes Domésticas: Riscos e Estratégias de Mitigação"** (IFSULDEMINAS — Campus Inconfidentes, Edital NIPE nº 37/2025).

## Medidas de Sanitização e Conformidade (LGPD)

Antes da disponibilização pública deste repositório, todos os artefatos passaram por auditoria de privacidade e ofuscação de segredos:

- **Credenciais e Chaves de API:** Chaves estáticas identificadas em análises de tráfego, senhas de bancada e *tokens* de sessão (`JWT`, `SessionID`, `WebRTC tokens`) foram removidos ou substituídos por variáveis de ambiente e marcadores `<REDACTED>`.
- **Identificadores de Hardware e Redes:** Endereços físicos (`MAC` / `BSSID`), números de série P2P (*Cloud ID* / *Serial Number*) e nomes de redes Wi-Fi (`ESSID`) foram anonimizados para impedir correlação geográfica ou acesso indevido a equipamentos reais.
- **Dados Pessoais (PII):** Documentos administrativos assinados, números de CPF, telefones pessoais e endereços de e-mail privados foram suprimidos das versões públicas dos relatórios.
- **Capturas Binárias:** *Dumps* brutos `.pcapng`, `.mitm` e gravações de vídeo de teste `.h264` foram excluídos do controle de versão público e substituídos por transcrições técnicas sanitizadas.

## Uso Estritamente Educacional e Defensivo

Os *scripts* e relatórios aqui documentados destinam-se exclusivamente ao ensino de Redes de Computadores, Cibersegurança Defensiva e conscientização de usuários domésticos (como a adoção de **WPA3 / IEEE 802.11w PMF** e segmentação de redes IoT). Não realize testes em dispositivos ou redes sem autorização formal e expressa de seus proprietários.
