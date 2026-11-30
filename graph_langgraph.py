"""Mesma topologia, construída com LangGraph (StateGraph + MemorySaver).

Requer: pip install langgraph
"""
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from nodes import (NOS, Estado, rota_apos_especialista, rota_apos_revisor,
                   rota_supervisor)


def construir_grafo():
    g = StateGraph(Estado)
    for nome, fn in NOS.items():
        g.add_node(nome, fn)

    g.add_edge(START, "supervisor")
    g.add_conditional_edges(
        "supervisor", rota_supervisor,
        {"tecnico": "tecnico", "financeiro": "financeiro",
         "comercial": "comercial", "humano": "humano"})
    for esp in ("tecnico", "financeiro", "comercial"):
        g.add_conditional_edges(
            esp, rota_apos_especialista,
            {"tecnico": "tecnico", "financeiro": "financeiro",
             "comercial": "comercial", "redator": "redator", "humano": "humano"})
    g.add_edge("redator", "revisor")
    g.add_conditional_edges(
        "revisor", rota_apos_revisor,
        {"redator": "redator", "finalizar": "finalizar", "humano": "humano"})
    g.add_edge("finalizar", END)
    g.add_edge("humano", END)
    # MemorySaver = persistência de estado por thread_id (checkpoint)
    return g.compile(checkpointer=MemorySaver())


def executar(estado: Estado) -> Estado:
    grafo = construir_grafo()
    cfg = {"configurable": {"thread_id": estado["id"]}}
    return grafo.invoke(estado, cfg)
