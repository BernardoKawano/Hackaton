# Seguranca - FIAP Secure Systems MVP

> Secao **obrigatoria** do entregavel. Cobre validacao de entradas, uso
> controlado de IA, tratamento de falhas, comunicacao entre servicos e os
> riscos residuais conhecidos.

## 1. Requisitos basicos de seguranca adotados

| Camada | Pratica |
|--------|---------|
| Transporte | Em producao, recomenda-se TLS no Gateway (terminacao em Nginx/Ingress). Em dev usamos HTTP local. |
| Autenticacao | Fora do escopo do MVP - documentado para ser adicionado (JWT no Gateway). |
| Secrets | Apenas via env vars (`.env` no `.gitignore`). `.env.example` versionado. |
| Logs | Estruturados (JSON via `structlog`), sem dados sensiveis ou conteudo de imagens. |
| Rede | Servicos internos so falam pela rede docker `fss-net`. So o Gateway e o Frontend expoem porta. |
| Containers | Imagens `python:3.11-slim` e `node:20-alpine` (superficie reduzida). Usuario root nao mitigado no MVP - melhoria documentada. |
| Dependencias | Versoes pinadas em `pyproject.toml`/`package.json`. CI roda lint + testes a cada push. |

## 2. Validacao e tratamento de entradas nao confiaveis

Aplicacao em **multiplas camadas**:

1. **Frontend (UX, nao seguranca)**: filtra extensoes e tamanho antes do envio.
2. **API Gateway**:
   - Rejeita arquivo vazio (`EMPTY_FILE`).
   - Rejeita acima do limite (`FILE_TOO_LARGE` 413).
   - Rate limit por IP (`slowapi`).
3. **upload-orchestration**:
   - Lista branca de MIMEs (`image/png`, `image/jpeg`, `application/pdf`).
   - **MIME real** detectado a partir do conteudo (`libmagic`/magic bytes),
     nao apenas o `Content-Type` enviado pelo cliente.
   - Nome de arquivo limitado a 255 chars; chave no MinIO usa UUID (sem
     dependencia do nome original, evita path traversal).
4. **processing**:
   - Limite de tempo na chamada a IA (`AI_TIMEOUT_SECONDS`).
   - Saida da IA validada com schema Pydantic estrito (`extra="forbid"`).

## 3. Uso controlado da IA - escopo e previsibilidade

- O **prompt e fechado** (versionado em `prompts/analyze_v1.md`). O usuario
  envia apenas a imagem; nao e possivel injetar texto que altere instrucoes.
- A **saida e tipada** (`AIAnalysisResult`). Qualquer campo extra ou faltante
  reprova a resposta.
- **Enums fechados** para severidade e prioridade.
- **Limites de tamanho** em todos os campos string.
- **Retry controlado** (1 tentativa). Apos isso, marca `ERRO`.
- **Provider trocavel**: ambiente sem chave (CI, devs novos) usa `MockProvider`
  deterministico.
- **Versionamento de prompt** (`PROMPT_VERSION = "v1"`) - mudanca de prompt
  exige bump explicito.

## 4. Tratamento seguro de falhas/comportamento inesperado da IA

| Evento | Acao |
|--------|------|
| Timeout | Conta como `AIProviderError` -> retry; se persistir, `analysis.failed`. |
| Resposta nao-JSON | Tenta limpar cercas markdown; se ainda invalida, `AIInvalidOutputError` -> retry. |
| Schema invalido | `AIInvalidOutputError` -> retry; se persistir, marca ERRO no banco e publica `analysis.failed`. |
| Excecao do SDK | Capturada como `AIProviderError`. Sem stack trace para o cliente final. |
| Mensagem corrompida na fila | Ack negativo sem requeue (`nack(requeue=False)`) -> vai para DLQ (`analysis.requested.dlq`). |

Mensagens de erro expostas ao usuario sao **genericas** ("A analise falhou:
{codigo}"). Detalhes ficam apenas nos logs estruturados.

## 5. Comunicacao entre servicos

- Toda comunicacao acontece dentro da rede docker `fss-net`. Apenas Gateway e
  Frontend tem porta publica.
- Nao ha credenciais cross-service no MVP (rede confiavel). Para producao,
  recomenda-se mTLS ou tokens de servico.
- Mensagens RabbitMQ sao **persistentes** e validadas pelo schema do consumer
  antes de virar acao no dominio.

## 6. Principais riscos e limitacoes

| Risco | Mitigacao no MVP | Acao recomendada para producao |
|-------|------------------|--------------------------------|
| Upload de arquivo malicioso (executavel disfarcado de PNG) | MIME real + lista branca | Adicionar antivirus (ClamAV) na pipeline |
| Vazamento de diagrama sensivel para o Gemini | Documentado em `ai-pipeline.md` | Rodar modelo on-prem ou ofuscar PII antes do envio |
| Prompt injection via imagem (texto na imagem instruindo o modelo) | Schema rigido reduz dano (campos fechados) | Filtros adicionais de extracao de texto antes do envio |
| Rate limit insuficiente | `slowapi` por IP no Gateway | Adicionar autenticacao + cota por usuario |
| Sem autenticacao | - | Adicionar OIDC (Keycloak/Auth0) com JWT validado no Gateway |
| Logs sem mascaramento robusto | Logamos apenas metadados (id, tamanho, content_type), nao conteudo | Adicionar pipeline de log com regex para mascarar PII |
| Imagens armazenadas indefinidamente no MinIO | - | TTL/lifecycle policy + criptografia at-rest |
| CI/CD sem verificacao de vulnerabilidades | - | Adicionar `pip-audit` / `npm audit` / Trivy na imagem |
| Container roda como root | - | Adicionar `USER nonroot` nos Dockerfiles |

## 7. Politicas de dados

- Diagrama original fica no MinIO sob `diagrams/{uuid}` (sem nome original).
- Resultado bruto da IA fica em `processing_results` (processing_db).
- Relatorio final fica em `reports` (reports_db).
- Sem retencao automatica no MVP - politica de TTL/expurgo deve ser definida
  antes de producao.

## 8. Resumo

O MVP segue defesa em profundidade nas areas exigidas: validacao multi-camada,
saida da IA com schema fechado, retry controlado, ambiente isolado por rede
docker, secrets fora do codigo, logs sem PII. Os pontos abertos (autenticacao,
mTLS, antivirus, retencao) estao **explicitamente listados** acima como
proximos passos para producao.
