"""Nós (agentes) e roteadores do fluxo de triagem de tickets.

Os nós são funções puras: recebem o estado e devolvem as atualizações.
Isso permite ligá-los tanto ao LangGraph (graph_langgraph.py) quanto ao
executor local mínimo (graph_local.py), sem duplicar regra de negócio.
"""
from __future__ import annotations

from typing import TypedDict

MAX_RETRIES = 2      # tentativas extras da ferramenta antes de escalar
MAX_REVISOES = 2     # voltas redator <-> revisor antes de escalar

CATEGORIAS = {
    "tecnico": ["erro", "não funciona", "nao funciona", "travou", "bug", "senha", "login"],
    "financeiro": ["cobrança", "cobranca", "fatura", "reembolso", "pagamento", "boleto"],
    "comercial": ["plano", "upgrade", "contrato", "preço", "preco", "proposta"],
}
LIMITE_REEMBOLSO = 500.0
PALAVRAS_PROIBIDAS = ["garantimos reembolso", "100% garantido"]


class Estado(TypedDict, total=False):
    id: str
    texto: str
    valor: float
    simular_falhas: int      # quantas chamadas da ferramenta vão falhar
    categoria: str
    tentativas: int          # chamadas da ferramenta já feitas
    dados_pedido: dict
    erro: str
    rascunho: str
    revisoes: int
    parecer: str
    status: str              # respondido | escalado_humano
    historico: list


def _log(estado: Estado, no: str, detalhe: str = "") -> list:
    return list(estado.get("historico", [])) + [f"{no}: {detalhe}".strip(": ")]


# ---------- ferramenta externa simulada ----------
def consultar_sistema(estado: Estado) -> dict:
    """Simula uma API interna. Falha enquanto tentativas < simular_falhas."""
    if estado.get("tentativas", 0) < estado.get("simular_falhas", 0):
        raise TimeoutError("API interna indisponível (timeout simulado)")
    return {"status_conta": "ativa", "ultimo_pedido": f"PED-{estado['id']}"}


# ---------- nós ----------
def supervisor(estado: Estado) -> dict:
    texto = estado["texto"].lower()
    for cat, palavras in CATEGORIAS.items():
        if any(p in texto for p in palavras):
            return {"categoria": cat, "tentativas": 0, "revisoes": 0,
                    "historico": _log(estado, "supervisor", f"classificou como {cat}")}
    return {"categoria": "indefinido",
            "historico": _log(estado, "supervisor", "categoria indefinida")}


def _especialista(nome: str):
    def no(estado: Estado) -> dict:
        tent = estado.get("tentativas", 0)
        try:
            dados = consultar_sistema(estado)
            return {"dados_pedido": dados, "erro": "", "tentativas": tent + 1,
                    "historico": _log(estado, nome, f"consulta OK (tentativa {tent + 1})")}
        except TimeoutError as e:
            return {"erro": str(e), "tentativas": tent + 1,
                    "historico": _log(estado, nome, f"FALHA: {e} (tentativa {tent + 1})")}
    no.__name__ = nome
    return no


tecnico = _especialista("tecnico")
financeiro = _especialista("financeiro")
comercial = _especialista("comercial")


def redator(estado: Estado) -> dict:
    cat = estado["categoria"]
    corpo = {
        "tecnico": "Identificamos seu caso técnico e já estamos acompanhando.",
        "financeiro": "Analisamos sua solicitação financeira.",
        "comercial": "Recebemos seu pedido comercial.",
    }[cat]
    # na 1ª versão o redator "esquece" o protocolo; o revisor devolve e ele corrige
    protocolo = f" Protocolo {estado['id']}." if estado.get("revisoes", 0) > 0 else ""
    if cat == "financeiro" and estado.get("valor", 0) > LIMITE_REEMBOLSO:
        corpo += " Garantimos reembolso integral."  # texto indevido, será barrado
        if estado.get("revisoes", 0) > 0:
            corpo = "Analisamos sua solicitação financeira. O valor será avaliado pela equipe responsável."
    texto = f"Olá! {corpo}{protocolo} Atenciosamente, Suporte."
    return {"rascunho": texto,
            "historico": _log(estado, "redator", f"rascunho v{estado.get('revisoes', 0) + 1}")}


def revisor(estado: Estado) -> dict:
    r = estado["rascunho"]
    problemas = []
    if "Protocolo" not in r:
        problemas.append("sem número de protocolo")
    if any(p in r.lower() for p in PALAVRAS_PROIBIDAS):
        problemas.append("promessa de reembolso não autorizada")
    rev = estado.get("revisoes", 0)
    if problemas:
        return {"parecer": "; ".join(problemas), "revisoes": rev + 1,
                "historico": _log(estado, "revisor", f"REPROVADO: {'; '.join(problemas)}")}
    return {"parecer": "ok", "historico": _log(estado, "revisor", "APROVADO")}


def humano(estado: Estado) -> dict:
    motivo = estado.get("erro") or estado.get("parecer") or "categoria indefinida"
    return {"status": "escalado_humano",
            "historico": _log(estado, "humano", f"escalado (motivo: {motivo})")}


def finalizar(estado: Estado) -> dict:
    return {"status": "respondido", "historico": _log(estado, "finalizar", "resposta enviada")}


# ---------- roteadores (arestas condicionais) ----------
def rota_supervisor(estado: Estado) -> str:
    return estado["categoria"] if estado["categoria"] in CATEGORIAS else "humano"


def rota_apos_especialista(estado: Estado) -> str:
    if estado.get("erro"):
        if estado["tentativas"] <= MAX_RETRIES:
            return estado["categoria"]   # retry no mesmo especialista
        return "humano"
    return "redator"


def rota_apos_revisor(estado: Estado) -> str:
    if estado["parecer"] == "ok":
        return "finalizar"
    return "redator" if estado["revisoes"] <= MAX_REVISOES else "humano"


NOS = {"supervisor": supervisor, "tecnico": tecnico, "financeiro": financeiro,
       "comercial": comercial, "redator": redator, "revisor": revisor,
       "humano": humano, "finalizar": finalizar}
