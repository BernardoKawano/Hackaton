# Pipeline de IA - Justificativa, Pratica e Limitacoes

## Abordagem escolhida (uma das exigidas pelo PDF)

> "Uso de LLM para geracao de relatorio tecnico estruturado, com implementacao
> de guardrails para controle de entrada, saida e mitigacao de alucinacoes" -
> combinada com **prompt engineering** com restricoes rigidas de formato.

Provedor: **Google Gemini 1.5 Flash** (multimodal). Variavel `AI_PROVIDER` aceita
`gemini` ou `mock`. O `MockProvider` roda em dev/CI sem custo, devolvendo
resposta deterministica que respeita o mesmo schema.

## Justificativa

| Criterio | Por que Gemini + LLM |
|----------|---------------------|
| Visao multimodal | Diagramas chegam como PNG/JPG/PDF; modelo le imagem nativamente. |
| Custo | Tier gratuito generoso para o flash; faz sentido para hackathon. |
| Saida estruturada | API suporta `response_mime_type=application/json`. |
| Velocidade vs precisao | Flash atende latencia tipica de 2-5s por imagem. |
| Trocavel | Atras de port `AIProvider`; trocar por OpenAI/Anthropic e adicionar arquivo. |

## Pipeline (etapas)

```mermaid
flowchart LR
    A[Imagem ou PDF do diagrama] --> B[Pre-validacao<br/>tamanho, MIME, magic bytes]
    B --> C{tipo}
    C -- imagem --> E[Chamada Gemini com prompt + image]
    C -- PDF --> D[Conversao primeira pagina<br/>pdf2image] --> E
    E --> F[Resposta texto JSON]
    F --> G[Sanitizacao<br/>remove cercas markdown]
    G --> H[Validacao Pydantic<br/>AIAnalysisResult]
    H -- ok --> J[Persistir + publicar evento]
    H -- falha --> K{retry restante?}
    K -- sim --> E
    K -- nao --> L[Marcar ERRO + publicar analysis.failed]
```

## Guardrails

### Entrada
- MIME real verificado via `libmagic` (com fallback de magic bytes).
- Tamanho maximo: `MAX_UPLOAD_MB` (default 10MB).
- Lista branca de tipos: `image/png`, `image/jpeg`, `application/pdf`.
- Nome de arquivo sanitizado (max 255 chars), chave no MinIO usa UUID.

### Prompt (engineering)
- Versionado: arquivo `prompts/analyze_v1.md` + constante `PROMPT_VERSION`.
- Contem: papel ("arquiteto senior"), tarefa, **regras rigidas de saida**,
  enums fixos, instrucao explicita de retornar arrays vazios se a imagem
  nao for um diagrama de arquitetura.
- O usuario **nao** influencia o prompt - apenas envia a imagem. Isso elimina
  vetores classicos de prompt injection via texto.

### Saida
- Pydantic `AIAnalysisResult` com `extra="forbid"`.
- Enum fechado para `severity` e `priority`.
- Limites de tamanho em todos os campos string (mitiga gera<U+00C3>oes infladas).
- Limpeza de cercas markdown caso o modelo desobedeca.

### Resiliencia
- 1 retry automatico em caso de saida invalida.
- Timeout configuravel (`AI_TIMEOUT_SECONDS`).
- Em falha definitiva: estado `ERRO` no `analysis`, evento `analysis.failed`
  publicado, mensagem original removida da fila (sem loop).

## Avaliacao do modelo

Para o MVP usamos avaliacao **qualitativa** com diagramas reais:
- Coletar 5-10 diagramas heterogeneos (microsservicos, monolito, mobile, etc.).
- Comparar `components/risks/recommendations` gerados com analise humana.
- Marcar acertos, falsos positivos e omissoes.

Avaliacao automatica fica como evolucao (custaria mais tokens e tempo).

## Limitacoes conhecidas

1. **Diagramas com texto pequeno ou rabiscados a mao**: degradam a leitura. O
   modelo pode pular componentes ou inferir errado.
2. **PDFs com varias paginas**: hoje analisamos so a primeira. Diagramas
   multipagina exigiriam pipeline de fan-out (uma analise por pagina + merge).
3. **Diagramas em ingles vs portugues**: o prompt pede saida em portugues; o
   modelo pode traduzir nomes proprios e gerar inconsistencia visual com a imagem.
4. **Custos / quota**: cada analise gasta tokens. Sem cache, reanalises de uma
   mesma imagem repetem o custo.
5. **Alucinacao residual**: mesmo com guardrails, o LLM pode inventar
   componentes plausiveis quando a imagem e ambigua. O usuario precisa
   tratar o relatorio como **assistivo**, nao autoritativo.
6. **Privacidade**: a imagem sai da nossa infra ate o Gemini. Diagramas com
   informacao sensivel (nomes de clientes reais, IPs) exigem rascunho/redacao
   antes do upload. Documentado em `security.md`.

## Como ativar o Gemini real

1. Obtenha uma chave em <https://aistudio.google.com/app/apikey>.
2. No arquivo `.env`:
   ```env
   AI_PROVIDER=gemini
   GEMINI_API_KEY=AIza...sua-chave...
   GEMINI_MODEL=gemini-1.5-flash
   ```
3. Reinicie o servico `processing`:
   ```bash
   docker compose -f infra/docker-compose.yml up -d --no-deps processing
   ```
4. Sem alteracao de codigo, o factory passa a usar `GeminiAIProvider`.

## Como rodar com mock (default)

Nada a configurar; `AI_PROVIDER=mock` e o padrao no `.env.example`. A resposta
e deterministica para a mesma imagem (hash SHA-256 dos bytes), util para QA
e demonstracao sem rede.
