"""Executor local mínimo (sem dependências) com a mesma topologia do LangGraph.

Serve para rodar/testar a PoC quando o langgraph não está instalado.
"""
from nodes import (NOS, Estado, rota_apos_especialista, rota_apos_revisor,
                   rota_supervisor)

ARESTAS = {
    "redator": lambda e: "revisor",
    "finalizar": lambda e: None,
    "humano": lambda e: None,
}


def executar(estado: Estado, limite_passos: int = 30) -> Estado:
    estado = dict(estado)
    atual = "supervisor"
    for _ in range(limite_passos):  # trava de segurança contra loops
        estado.update(NOS[atual](estado))
        if atual == "supervisor":
            atual = rota_supervisor(estado)
        elif atual in ("tecnico", "financeiro", "comercial"):
            atual = rota_apos_especialista(estado)
        elif atual == "revisor":
            atual = rota_apos_revisor(estado)
        else:
            atual = ARESTAS[atual](estado)
        if atual is None:
            return estado
    raise RuntimeError("limite de passos excedido")
