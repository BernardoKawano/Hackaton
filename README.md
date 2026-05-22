# FIAP Secure Systems - MVP de Analise de Diagramas com IA

> Hackathon Integrado **IA para Devs (IADT) + Software Architecture (SOAT)**.
> Empresa ficticia: **FIAP Secure Systems**.

## Video demonstrativo

Link do YouTube: **[adicionar aqui depois]**

## 1. O problema

Empresas que operam sistemas distribuidos possuem dezenas de diagramas de arquitetura
armazenados como imagens ou PDFs. Esses diagramas sao analisados manualmente em revisoes
arquiteturais, auditorias e discussoes tecnicas. O processo demanda muito tempo, depende
de especialistas e nao escala.

Este MVP recebe um diagrama de arquitetura e devolve automaticamente uma analise tecnica
com **componentes identificados**, **possiveis riscos arquiteturais** e
**recomendacoes basicas**.

## 2. Arquitetura proposta

4 microsservicos em **Clean Architecture**, comunicando por **REST** (sincrono) e
**RabbitMQ** (assincrono). Cada servico tem **banco proprio**. Toda chamada de IA
fica atras de uma **porta** (Hexagonal), o que permite trocar provedor (Gemini, OpenAI,
mock) sem tocar no dominio.

```mermaid
flowchart LR
    User[Usuario navegador]
    UI[Frontend React/Tailwind]
    GW[API Gateway BFF]
    UP[upload-orchestration]
    Storage[(MinIO)]
    Queue{{RabbitMQ}}
    PROC[processing]
    AI[Google Gemini API]
    REP[reports]
    DB1[(uploads_db)]
    DB2[(processing_db)]
    DB3[(reports_db)]

    User --> UI --> GW
    GW -->|REST| UP
    GW -->|REST| REP
    UP --> Storage
    UP --> DB1
    UP -->|publish analysis.requested| Queue
    Queue --> PROC --> Storage
    PROC -->|prompt + imagem| AI
    PROC --> DB2
    PROC -->|publish completed/failed| Queue
    Queue --> REP --> DB3
    Queue -->|completed/failed| UP
```

Detalhes em [`docs/architecture.md`](docs/architecture.md).

### Servicos

| Servico | Porta | Responsabilidade |
|---------|------:|------------------|
| `api-gateway` (BFF) | 8000 | Ponto unico de entrada do frontend; CORS, rate limit, logs. |
| `upload-orchestration` | 8001 | Recebe arquivo, valida MIME real e tamanho, guarda no MinIO, publica evento, mantem status. |
| `processing` | 8002 | Consome `analysis.requested`, chama IA com guardrails, persiste resultado, publica `analysis.completed/failed`. |
| `reports` | 8003 | Monta relatorio estruturado e expoe consulta. |

Infraestrutura: **PostgreSQL** (3 BDs logicos), **RabbitMQ** (com filas e DLQ
pre-criadas), **MinIO** (storage S3-compativel), **Frontend React/Vite/Tailwind**.

### Estados de uma analise

`RECEBIDO` -> `EM_PROCESSAMENTO` -> (`ANALISADO` | `ERRO`)

Transicoes invalidas sao bloqueadas no proprio dominio.

## 3. Como rodar

### Requisitos

- Docker Desktop (ou Docker Engine + Docker Compose v2).
- ~3 GB livres (imagens + volumes).
- Para desenvolvimento local sem Docker: Python 3.11+ e Node 20+.

### Subindo tudo via Docker (recomendado)

```bash
cp .env.example .env
docker compose -f infra/docker-compose.yml up --build
```

Servicos disponiveis:

- Frontend: <http://localhost:5173>
- API Gateway (Swagger): <http://localhost:8000/docs>
- RabbitMQ Management: <http://localhost:15672> (user/pass `fiap`/`fiap_local_pwd`)
- MinIO Console: <http://localhost:9001> (mesmas credenciais)

### Habilitando o Gemini real

A chave sera adicionada depois. Por padrao roda com `MockProvider` deterministico.

```env
# .env
AI_PROVIDER=gemini
GEMINI_API_KEY=AIza... (obter em https://aistudio.google.com/app/apikey)
GEMINI_MODEL=gemini-1.5-flash
```

```bash
docker compose -f infra/docker-compose.yml up -d --no-deps processing
```

## 4. Como rodar os testes

### Python (cada servico)

```bash
python -m venv .venv && .venv\Scripts\activate   # Windows
# ou: source .venv/bin/activate                  # Linux/Mac

pip install ./shared
pip install -e ./services/upload-orchestration[dev]
pip install -e ./services/processing[dev]
pip install -e ./services/reports[dev]
pip install -e ./services/api-gateway[dev]

cd services/upload-orchestration && python -m pytest -q
cd ../processing             && python -m pytest -q
cd ../reports                && python -m pytest -q
cd ../api-gateway            && python -m pytest -q
```

### Frontend

```bash
cd frontend
npm install
npm run test
npm run build
```

### CI/CD

GitHub Actions em `.github/workflows/ci.yml`:
- Matriz por servico Python (lint + pytest).
- Frontend (vitest + build).
- Build smoke das 5 imagens Docker.

## 5. Estrutura do repositorio

```
.
|-- services/
|   |-- api-gateway/             # BFF (FastAPI + slowapi)
|   |-- upload-orchestration/    # POST /analyses, valida e publica evento
|   |-- processing/              # Consome fila, chama IA, valida saida
|   `-- reports/                 # Monta e expoe relatorios
|-- frontend/                    # React + Vite + Tailwind
|-- shared/fss_shared/           # Contratos Pydantic compartilhados
|-- infra/
|   |-- docker-compose.yml
|   |-- postgres/init-multi-db.sh
|   |-- rabbitmq/{rabbitmq.conf, definitions.json}
|   `-- minio/create-bucket.sh
|-- docs/
|   |-- architecture.md          # Visao tecnica + decisoes
|   |-- ai-pipeline.md           # IA: justificativa, pipeline, guardrails, limitacoes
|   |-- security.md              # Secao obrigatoria de seguranca
|   `-- api-contracts.md         # Contratos REST + eventos
|-- .github/workflows/ci.yml
|-- .env.example
`-- README.md
```

## 6. Pipeline de IA (resumo)

- Provedor: **Google Gemini 1.5 Flash** (multimodal, visao nativa).
- **Mock** deterministico ativo por default - permite dev/CI sem chave.
- Prompt **versionado** (`prompts/analyze_v1.md`), pede saida JSON com schema fixo.
- Saida validada com Pydantic (`AIAnalysisResult`) - `extra="forbid"`.
- 1 retry automatico em caso de saida invalida; depois marca `ERRO`.
- Detalhes completos: [`docs/ai-pipeline.md`](docs/ai-pipeline.md).

## 7. Seguranca (secao obrigatoria)

Resumo: validacao de MIME real (`libmagic` + magic bytes), lista branca de tipos,
limite de tamanho, rate limit por IP, CORS restritivo, secrets so via env vars,
logs estruturados sem PII, schema fechado na saida da IA, retry controlado, rede
docker isolada.

Documentacao completa, riscos residuais e proximos passos para producao em
[`docs/security.md`](docs/security.md).

## 8. Status

- [x] Upload (PNG/JPG/PDF) + validacao MIME real
- [x] Fila assincrona (RabbitMQ) com DLQ
- [x] Processamento via IA com guardrails
- [x] Relatorio estruturado (componentes, riscos, recomendacoes)
- [x] Consulta de status (`RECEBIDO/EM_PROCESSAMENTO/ANALISADO/ERRO`)
- [x] 4 microsservicos em Clean Architecture
- [x] Banco por servico
- [x] Frontend React simples e responsivo (3 telas)
- [x] Docker Compose pronto para `up`
- [x] CI (GitHub Actions): testes Python, testes front, smoke build de imagens
- [x] Documentacao: arquitetura, IA, contratos, seguranca
- [x] Testes unitarios em todos os servicos e no frontend
- [ ] Autenticacao de usuario (fora do escopo MVP)
- [ ] Manifestos K8s (evolucao - Compose atende ao requisito)
