# Triagem de Tickets com Orquestração Multiagente

PoC do **Tema 4: Orquestração de Agentes, Sistemas Multiagentes e Automação Inteligente** (AV3, Machine Learning).

## Objetivo

Demonstrar, em uma prova de conceito executável, a orquestração de etapas especializadas em um fluxo com estado compartilhado, transições controladas, retentativas limitadas, revisão automática e escalonamento para humano, aplicada à triagem de tickets de suporte.

## Problema empresarial

Equipes de suporte recebem tickets de áreas diferentes (técnico, financeiro, comercial). Triar manualmente é lento, e respostas sem padrão ou com promessas indevidas (ex.: reembolso acima do limite) geram risco. A PoC automatiza o fluxo com agentes especializados, revisão automática e escalonamento para humano.

## Arquitetura

```
            ┌────────────┐
 ticket ──▶ │ supervisor │── categoria indefinida ──────────────┐
            └─────┬──────┘                                      │
     ┌────────────┼────────────┐                                │
     ▼            ▼            ▼                                │
 [tecnico]   [financeiro]  [comercial]   ◀── retry (até 2x) ──┐ │
     └────────────┼────────────┘  (consulta API simulada)     │ │
         sucesso  │   falha persistente ───────────────────────┼─┤
                  ▼                                            │ │
             [redator] ◀──────── reprovado (até 2x) ──┐        │ │
                  ▼                                   │        │ │
             [revisor] ───────────────────────────────┘        │ │
                  │ aprovado         reprovações esgotadas ────┼─┤
                  ▼                                            │ ▼
            [finalizar]                                      [humano]
```

| Componente | Responsabilidade |
|---|---|
| supervisor | Classifica o ticket e delega ao especialista |
| tecnico / financeiro / comercial | Consultam o sistema interno (ferramenta simulada) com retry |
| redator | Gera o rascunho da resposta |
| revisor | Valida regras (protocolo, promessas proibidas); devolve ao redator |
| humano | Destino de escalonamento (falha persistente, categoria desconhecida, revisão esgotada) |

Estado compartilhado (`Estado` em `nodes.py`) carrega categoria, tentativas, rascunho, parecer e histórico de transições. No LangGraph, o `MemorySaver` persiste o estado por `thread_id`.

## Estrutura

```
nodes.py             # nós e roteadores (regra de negócio)
graph_langgraph.py   # grafo em LangGraph (StateGraph + MemorySaver)
graph_local.py       # executor local sem dependências (mesma topologia)
main.py              # roda os casos de data/tickets.json e grava evidencias/
data/tickets.json    # 7 casos de teste documentados
tests/test_flow.py   # testes automatizados (pytest)
evidencias/          # saídas geradas
```

## Como executar

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # sem segredos reais; a PoC base não exige chaves
python main.py              # usa LangGraph se instalado
python main.py --local      # força o executor local
pytest -q
```

## Casos de teste

| ID | Cenário | Esperado |
|---|---|---|
| T001–T003 | Fluxo feliz (técnico, financeiro, comercial) | respondido |
| T004 | Falha simulada da API 1x, recupera no retry | respondido |
| T005 | Reembolso alto: revisor barra promessa indevida | respondido |
| T006 | Falha persistente da API | escalado_humano |
| T007 | Assunto fora do escopo | escalado_humano |

Evidências em `evidencias/`:
- `resultados.json`: status, passos, tempo e histórico de transições de cada ticket;
- `execucao.txt`: saída de `python main.py`;
- `pytest.txt`: saída de `pytest -q`.

As evidências registradas foram geradas com o executor local (campo `motor` em `resultados.json`). Com o LangGraph instalado, rode `python main.py` e `pytest -q` de novo para registrar o motor `langgraph`.

## Limitações

- Classificação por regras (palavras-chave) e API de sistema simulada: não há LLM nem serviços reais na PoC base. Trocar o `supervisor` e o `redator` por chamadas a um LLM é a evolução natural, com a ressalva de que resultados deixam de ser determinísticos.
- Revisor baseado em regras simples.
- Sem fila, concorrência ou persistência em banco (o checkpoint do LangGraph é em memória).

## Autoria e fontes

Estrutura de código gerada com apoio de IA generativa (Claude) e adaptada/validada pela equipe. Tecnologias: Python, LangGraph, pytest. Preencha aqui a divisão de contribuições por integrante.
