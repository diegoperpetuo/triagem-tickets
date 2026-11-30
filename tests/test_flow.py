import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from graph_local import executar  # noqa: E402


def base(**kw):
    e = {"id": "TX", "texto": "meu login não funciona", "valor": 0, "simular_falhas": 0}
    e.update(kw)
    return e


def test_fluxo_feliz_passa_por_revisor_e_finaliza():
    r = executar(base())
    assert r["status"] == "respondido"
    assert r["categoria"] == "tecnico"
    assert any("revisor: APROVADO" in h for h in r["historico"])


def test_revisor_devolve_rascunho_sem_protocolo():
    r = executar(base())
    assert any("REPROVADO: sem número de protocolo" in h for h in r["historico"])


def test_falha_simulada_recupera_com_retry():
    r = executar(base(simular_falhas=1))
    assert r["status"] == "respondido"
    assert sum("FALHA" in h for h in r["historico"]) == 1


def test_falha_persistente_escala_para_humano():
    r = executar(base(simular_falhas=5))
    assert r["status"] == "escalado_humano"


def test_promessa_indevida_de_reembolso_e_barrada():
    r = executar(base(texto="cobrança errada, quero reembolso", valor=900))
    assert any("promessa de reembolso" in h for h in r["historico"])
    assert r["status"] == "respondido"
    assert "Garantimos" not in r["rascunho"]


def test_categoria_indefinida_vai_para_humano():
    r = executar(base(texto="qual a previsão do tempo?"))
    assert r["status"] == "escalado_humano"
