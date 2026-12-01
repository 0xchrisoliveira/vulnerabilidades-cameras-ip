# Reconstrução Sanitizada dos Fluxos de API Interceptados (`mitmproxy`)

> **Nota de Privacidade e Ética:** Este documento substitui os arquivos binários `capturanuvem.mitm` e `filtered_flows` para fins de auditoria acadêmica pública. Todos os *tokens* JWT, chaves criptográficas, identificadores de dispositivo (*Serial Number* / *Cloud ID*) e dados pessoais (PII) foram substituídos por marcadores `<REDACTED_*>`.

---

## 1. Delegação Indevida de Credenciais de Nuvem (OWASP API2:2023)

- **Host:** `caps.jftechws.com`
- **Método / Contexto:** Consulta de capacidades de armazenamento em nuvem (*Cloud Disk*) logo após autenticação no aplicativo.

```http
HTTP/1.1 200 OK
Content-Type: application/json

{
  "msg": "success",
  "code": 2000,
  "data": {
    "cloudStorage": {
      "BucketName": "oss-us-cloud-disk-01",
      "DomainName": "oss-us-cloud-disk-01.oss-us-west-1.myhuaweicloud.com",
      "AccessKey": "<REDACTED_HUAWEI_OSS_ACCESS_KEY>",
      "SecretKey": "<REDACTED_HUAWEI_OSS_SECRET_KEY>"
    }
  }
}
```

**Observação técnica:** A consulta DNS posterior ao domínio retornou `NXDOMAIN`, evidenciando presença de *mock data* / credenciais legadas mantidas em produção sem uso de *Pre-Signed URLs*.

---

## 2. Compartilhamento Excessivo de PII com Domínio Publicitário (OWASP API3:2023)

- **Host:** `promotion-en.xmeye.net`
- **Cabeçalhos de Autenticação:** `Authorization: <REDACTED_JWT_TOKEN>`

```http
POST /ad/promotion HTTP/1.1
Host: promotion-en.xmeye.net
Authorization: <REDACTED_JWT_TOKEN>
Content-Type: application/json

{
  "uuid": "xmeye",
  "username": "usuario@exemplo.com",
  "accessKey": "<REDACTED_CLIENT_ACCESS_KEY>"
}
```

---

## 3. Solicitação de Token de Streaming WebRTC por Serial Number (OWASP API1:2023)

- **Endpoint:** `https://api-sa.jftechws.com/gwp/v3/rtc/device/token`

```http
POST /gwp/v3/rtc/device/token HTTP/1.1
Host: api-sa.jftechws.com
Authorization: <REDACTED_JWT_TOKEN>
Content-Type: application/json

{
  "SerialNumber": "<REDACTED_DEVICE_SERIAL_NUMBER>",
  "channel": 0
}
```

```http
HTTP/1.1 200 OK
Content-Type: application/json

{
  "code": 2000,
  "data": {
    "token": "<REDACTED_WEBRTC_SESSION_TOKEN>"
  }
}
```

---

## 4. Exposição de Metadados Comportamentais (*Pattern of Life*)

- **Endpoint:** `.../getDeviceAlarmList/...`
- **Tamanho médio da resposta:** ~35 KB em JSON contendo histórico sequencial de eventos `VideoMotion` com *timestamps* exatos e referências para capturas de imagem em nuvem.
