"""Executa a PoC sobre data/tickets.json e grava evidências.

Uso:
    python main.py            # usa LangGraph se instalado; senão, executor local
    python main.py --local    # força o executor local
"""
import json
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).parent


def escolher_executor(forcar_local: bool):
    if not forcar_local:
        try:
            from graph_langgraph import executar
            return "langgraph", executar
        except ImportError:
            pass
    from graph_local import executar
    return "local", executar


def main():
    motor, executar = escolher_executor("--local" in sys.argv)
    tickets = json.loads((RAIZ / "data" / "tickets.json").read_text(encoding="utf-8"))
    resultados = []
    for t in tickets:
        ini = time.perf_counter()
        final = executar({k: v for k, v in t.items() if k != "esperado"})
        ms = (time.perf_counter() - ini) * 1000
        ok = final["status"] == t["esperado"]
        resultados.append({"id": t["id"], "categoria": final.get("categoria"),
                           "status": final["status"], "esperado": t["esperado"],
                           "passou": ok, "passos": len(final["historico"]),
                           "ms": round(ms, 2), "historico": final["historico"]})
        print(f"[{'OK' if ok else 'XX'}] {t['id']} -> {final['status']:<16} "
              f"({len(final['historico'])} passos)")
    total = len(resultados)
    acertos = sum(r["passou"] for r in resultados)
    resumo = {"motor": motor, "total": total, "acertos": acertos,
              "taxa": round(acertos / total, 3), "resultados": resultados}
    saida = RAIZ / "evidencias" / "resultados.json"
    saida.write_text(json.dumps(resumo, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nmotor={motor} | {acertos}/{total} casos conforme o esperado | {saida}")


if __name__ == "__main__":
    main()
