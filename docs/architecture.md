# Arquitetura - FIAP Secure Systems MVP

## Visao geral

O sistema e composto por **4 microsservicos**, infraestrutura compartilhada
(banco, fila, storage) e um **frontend** React. A comunicacao usa **REST sincrono**
para leituras/uploads e **mensageria assincrona** (RabbitMQ) para o processamento
da IA, evitando bloquear o usuario durante uma analise potencialmente longa.

## Diagrama logico

```mermaid
flowchart LR
    subgraph publico [Camada publica]
      User[Usuario navegador]
      UI[Frontend React]
    end
    subgraph borda [Borda]
      GW[API Gateway BFF]
    end
    subgraph dominio [Microsservicos de dominio]
      UP[upload-orchestration]
      PROC[processing]
      REP[reports]
    end
    subgraph infra [Infraestrutura]
      Storage[(MinIO)]
      Queue{{RabbitMQ}}
      DBU[(uploads_db)]
      DBP[(processing_db)]
      DBR[(reports_db)]
      AI[Google Gemini API]
    end

    User --> UI --> GW
    GW -->|REST| UP
    GW -->|REST| REP
    UP --> Storage
    UP --> DBU
    UP -->|publish analysis.requested| Queue
    Queue -->|consume| PROC
    PROC --> Storage
    PROC -->|HTTPS| AI
    PROC --> DBP
    PROC -->|publish analysis.completed/failed| Queue
    Queue -->|consume completed| REP
    REP --> DBR
    Queue -->|consume completed/failed| UP
```

## Decisoes arquiteturais

### Por que microsservicos?
Exigido pelo PDF, e a separacao funcional fica clara: upload, processamento (IA)
e relatorios tem ciclos de vida e escala diferentes.

### Por que Clean Architecture em cada servico?
Para isolar regras de negocio (dominio puro) das tecnologias (FastAPI, SQLAlchemy,
MinIO, RabbitMQ, Gemini). Facilita testes (com fakes para portas) e troca de
adapters (ex.: trocar Gemini por OpenAI nao toca o dominio).

Cada servico segue:
- `domain/` - entidades + erros + portas (interfaces).
- `application/` - casos de uso, orquestram dominio + portas.
- `infrastructure/` - adapters concretos (DB, MinIO, RabbitMQ, Gemini, MockAI).
- `interface/` - HTTP routers (FastAPI), schemas de borda, dependency injection.

### Por que mensageria?
A analise por LLM pode levar varios segundos. Manter o request HTTP aberto e
fragil. Com RabbitMQ:
- Upload responde em milissegundos com `RECEBIDO`.
- Processing consome em background e atualiza estado.
- Reports recebe o resultado e monta o relatorio.

Eventos definidos:

| Evento | Publica | Consome |
|--------|---------|---------|
| `analysis.requested` | upload-orchestration | processing |
| `analysis.completed` | processing | reports + upload-orchestration |
| `analysis.failed` | processing | upload-orchestration |

### Por que Postgres unico com 3 BDs?
Cumpre o requisito "BD por servico" (cada um so acessa o proprio) sem precisar
subir 3 instancias separadas no dev local. Em producao, basta apontar cada
`DATABASE_URL` para uma instancia separada (Aurora, RDS, Neon, etc.).

### Por que MinIO?
S3-compativel, roda em container, nao precisa de credenciais de cloud, mas o
codigo (cliente `minio`) tambem fala com S3 real sem alteracoes.

### Por que React + Vite + Tailwind?
- React: ecossistema maduro, exigencia comum.
- Vite: dev server muito rapido, build simples.
- Tailwind: design simples e intuitivo (requisito do usuario) sem framework UI pesado.

## Fluxo detalhado (caminho feliz)

1. Usuario seleciona PNG/JPG/PDF na tela de upload.
2. Frontend envia `multipart/form-data` para `POST /analyses` no Gateway.
3. Gateway valida tamanho/CORS/rate limit e encaminha para `upload-orchestration`.
4. `upload-orchestration`:
   - Detecta MIME real (libmagic / magic bytes).
   - Cria entidade `Analysis` (status `RECEBIDO`).
   - Persiste arquivo no MinIO sob `diagrams/{uuid}`.
   - Persiste linha em `analyses` (uploads_db).
   - Publica `analysis.requested` no RabbitMQ.
5. `processing` consome `analysis.requested`:
   - Baixa arquivo do MinIO.
   - Chama `AIProvider.analyze(...)` (Mock ou Gemini).
   - Valida saida com `AIAnalysisResult` (Pydantic). Se invalida, retry 1x.
   - Sucesso -> persiste em `processing_results` (processing_db) + publica `analysis.completed`.
   - Falha definitiva -> persiste e publica `analysis.failed`.
6. `reports` consome `analysis.completed`:
   - Monta `Report` (ordena riscos por severidade).
   - Persiste em `reports` (reports_db).
7. `upload-orchestration` tambem consome `analysis.completed/failed` para
   atualizar o status visivel no frontend (`ANALISADO` ou `ERRO`).
8. Frontend faz polling a cada 3 segundos em `GET /analyses/{id}` e, quando
   `ANALISADO`, busca `GET /reports/{id}` e renderiza o laudo.

## Estados

```
RECEBIDO -> EM_PROCESSAMENTO -> ANALISADO
                            \
                             -> ERRO
```

Transicoes invalidas sao bloqueadas no dominio (`Analysis.transition_to`).

## Onde cada coisa mora

| Preocupacao | Onde |
|-------------|------|
| Validar MIME real | `upload-orchestration/.../mime_validator.py` |
| Validar tamanho | dominio + gateway |
| Quebrar PDF em imagens | `processing/.../gemini_provider.py` |
| Prompt template | `processing/.../prompts.py` + `prompts/analyze_v1.md` |
| Schema rigido da IA | `shared/fss_shared/contracts.py::AIAnalysisResult` |
| Retry da IA | `processing/.../analyze_diagram.py` |
| Rate limit | `api-gateway/.../main.py` |
| CORS | `api-gateway/.../main.py` |
| Logs JSON | `*/logging_setup.py` |
