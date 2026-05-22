# Contratos de API - FIAP Secure Systems

Versao do schema: **1.0.0** (`SCHEMA_VERSION` em `shared/fss_shared/contracts.py`).

## REST publico (via API Gateway)

Base URL local: `http://localhost:8000`

### `POST /analyses`

Faz upload de um diagrama e cria uma analise.

- Request: `multipart/form-data`
  - `file`: arquivo (`image/png`, `image/jpeg`, `application/pdf`)
- Response 201:

```json
{
  "id": "f3e7c1a2-9b6f-4f5d-9b2a-2b6c3d4e5f6a",
  "status": "RECEBIDO",
  "filename": "arquitetura.png",
  "content_type": "image/png",
  "size_bytes": 12345,
  "created_at": "2026-05-04T22:30:00Z",
  "updated_at": "2026-05-04T22:30:00Z",
  "error": null
}
```

- Erros:
  - 400 - tipo invalido / arquivo vazio / muito grande
  - 413 - excede `MAX_UPLOAD_MB`
  - 500 - falha de infra (storage/db)

### `GET /analyses/{id}`

Consulta o status de uma analise.

- Response 200: mesmo schema acima, com `status` em `RECEBIDO | EM_PROCESSAMENTO | ANALISADO | ERRO`.
- 404 quando o id nao existe.

### `GET /analyses`

Lista paginada (mais recentes primeiro). Query params: `limit` (default 20, max 100), `offset`.

- Response 200:

```json
{
  "items": [ /* AnalysisDTO[] */ ],
  "limit": 20,
  "offset": 0,
  "total": 42
}
```

### `GET /reports/{analysis_id}`

Retorna o relatorio tecnico estruturado.

- Response 200:

```json
{
  "analysis_id": "f3e7c1a2-...",
  "summary": "Texto curto descrevendo o sistema observado.",
  "components": [
    { "name": "API Pedidos", "type": "api", "description": "Recebe pedidos REST." }
  ],
  "risks": [
    {
      "title": "Banco unico sem replica",
      "severity": "ALTA",
      "description": "...",
      "related_components": ["DB Principal"]
    }
  ],
  "recommendations": [
    { "title": "Adicionar replica de leitura", "description": "...", "priority": "ALTA" }
  ],
  "generated_at": "2026-05-04T22:31:00Z",
  "schema_version": "1.0.0"
}
```

- 404 quando ainda nao existe relatorio (analise pode estar em processamento).

## Eventos (RabbitMQ)

Exchange `analysis.events` (topic). Routing keys = nome da fila.

### `analysis.requested`

Publicado por `upload-orchestration` apos persistir o arquivo.

```json
{
  "analysis_id": "uuid",
  "object_key": "diagrams/uuid.png",
  "content_type": "image/png",
  "filename": "arquitetura.png",
  "schema_version": "1.0.0"
}
```

Consumido por `processing`.

### `analysis.completed`

Publicado por `processing` quando a IA retorna saida valida.

```json
{
  "analysis_id": "uuid",
  "result": { /* AIAnalysisResult */ },
  "schema_version": "1.0.0"
}
```

Consumido por `reports`.

### `analysis.failed`

Publicado por `processing` quando a analise falha definitivamente
(apos as tentativas de retry).

```json
{
  "analysis_id": "uuid",
  "error_code": "AI_INVALID_OUTPUT",
  "error_message": "Resposta nao passou no schema apos retry.",
  "schema_version": "1.0.0"
}
```

Consumido por `reports` (para registrar status `ERRO` no proprio servico, opcional)
e por `upload-orchestration` (para atualizar status da analise).

## Codigos de erro padronizados

| Codigo | Significado |
|--------|-------------|
| `INVALID_FILE_TYPE` | MIME real nao permitido. |
| `FILE_TOO_LARGE` | Arquivo excede `MAX_UPLOAD_MB`. |
| `STORAGE_UNAVAILABLE` | Falha ao gravar no MinIO. |
| `AI_PROVIDER_ERROR` | Erro de comunicacao com a IA. |
| `AI_INVALID_OUTPUT` | Saida da IA reprovada no schema apos retry. |
| `INTERNAL_ERROR` | Erro inesperado. |
