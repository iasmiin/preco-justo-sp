"""Roda as 50 buscas de avaliação em cada configuração de modelo e mede o acerto.

Uso:
    python avaliar.py            # chama a API só para as buscas que ainda não têm resposta salva
    python avaliar.py --pontuar  # não chama a API; só recalcula as métricas com as respostas salvas

As respostas ficam em busca/respostas/, então rodar de novo não gasta créditos.
O resumo vai para docs/busca/avaliacao.json, que a página da demo lê.
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from consultas import CONSULTAS
from extrator import CAMPOS, CAMPOS_NUMERICOS, CAMPOS_SIM_NAO, SISTEMA, extrair

AQUI = Path(__file__).parent
RESPOSTAS = AQUI / "respostas"
SAIDA = AQUI.parent / "docs" / "busca" / "avaliacao.json"

CONFIGURACOES = [
    {"modelo": "claude-haiku-5-5", "esforco": "low", "nome": "Claude Haiku 5.5"},
    {"modelo": "claude-opus-5-5", "esforco": "low", "nome": "Claude Opus 5.5 (esforço baixo)"},
    {"modelo": "claude-opus-5-5", "esforco": "medium", "nome": "Claude Opus 5.5 (esforço médio)"},
]

VAZIO = {"negociacao": None, "bairros": [], **{c: None for c in CAMPOS_NUMERICOS + CAMPOS_SIM_NAO},
         "abaixo_do_mercado": False}


def _vazio(campo, valor):
    return valor == VAZIO[campo]


def comparar(consulta: dict, filtros: dict) -> dict:
    """Devolve, para cada campo, se a resposta do modelo está certa."""
    esperado = {**VAZIO, **consulta["esperado"]}
    aceita = consulta.get("aceita", {})
    certos = {}
    for campo in CAMPOS:
        previsto = filtros.get(campo)
        if campo == "bairros":
            obrigatorios = set(esperado["bairros"])
            permitidos = obrigatorios | set(consulta.get("bairros_aceitos", []))
            certos[campo] = obrigatorios <= set(previsto or []) <= permitidos
        elif campo in CAMPOS_NUMERICOS:
            opcoes = [esperado[campo], *aceita.get(campo, [])]
            certos[campo] = any(
                (o is None and previsto is None)
                or (o is not None and previsto is not None and abs(float(previsto) - o) < 0.5)
                for o in opcoes
            )
        else:
            certos[campo] = previsto in [esperado[campo], *aceita.get(campo, [])]
    return certos


def pontuar(consulta: dict, resposta: dict) -> dict:
    if resposta["filtros"] is None:
        certos = {c: False for c in CAMPOS}
    else:
        certos = comparar(consulta, resposta["filtros"])
    esperado = {**VAZIO, **consulta["esperado"]}
    filtros = resposta["filtros"] or {}
    return {
        "certos": certos,
        "exata": all(certos.values()),
        # campos que a busca pedia e o modelo acertou
        "pedidos": [c for c in CAMPOS if not _vazio(c, esperado[c])],
        # campos que o modelo preencheu
        "preenchidos": [c for c in CAMPOS if not _vazio(c, filtros.get(c, VAZIO[c]))],
    }


def resumir(config: dict, respostas: dict) -> dict:
    detalhes, por_categoria = [], {}
    pedidos_certos = pedidos_total = preenchidos_certos = preenchidos_total = 0
    for c in CONSULTAS:
        r = respostas[str(c["id"])]
        p = pontuar(c, r)
        pedidos_total += len(p["pedidos"])
        pedidos_certos += sum(p["certos"][f] for f in p["pedidos"])
        preenchidos_total += len(p["preenchidos"])
        preenchidos_certos += sum(p["certos"][f] for f in p["preenchidos"])
        cat = por_categoria.setdefault(c["categoria"], [0, 0])
        cat[0] += p["exata"]
        cat[1] += 1
        detalhes.append({"id": c["id"], "filtros": r["filtros"], "erro": r["erro"], "exata": p["exata"],
                         "campos_errados": [f for f, ok in p["certos"].items() if not ok],
                         "segundos": r["segundos"], "custo_usd": r["custo_usd"]})
    n = len(CONSULTAS)
    segundos = sorted(r["segundos"] for r in respostas.values())
    return {
        **config,
        "buscas_exatas": sum(d["exata"] for d in detalhes) / n,
        "campos_pedidos_atendidos": pedidos_certos / pedidos_total,
        "campos_preenchidos_corretos": preenchidos_certos / max(preenchidos_total, 1),
        "por_categoria": {k: v[0] / v[1] for k, v in por_categoria.items()},
        "por_campo": {f: sum(pontuar(c, respostas[str(c["id"])])["certos"][f] for c in CONSULTAS) / n
                      for f in CAMPOS},
        "segundos_mediana": segundos[n // 2],
        "custo_total_usd": sum(r["custo_usd"] for r in respostas.values()),
        "custo_por_mil_buscas_usd": 1000 * sum(r["custo_usd"] for r in respostas.values()) / n,
        "detalhes": detalhes,
    }


def rodar(config: dict) -> dict:
    import anthropic

    arquivo = RESPOSTAS / f"{config['modelo']}_{config['esforco']}.json"
    salvas = json.loads(arquivo.read_text(encoding="utf-8")) if arquivo.exists() else {}
    faltando = [c for c in CONSULTAS if str(c["id"]) not in salvas or salvas[str(c["id"])]["erro"]]
    if not faltando:
        return salvas

    cliente = anthropic.Anthropic()
    print(f"{config['nome']}: {len(faltando)} buscas")

    def uma(c):
        try:
            return c["id"], extrair(cliente, c["texto"], config["modelo"], config["esforco"])
        except anthropic.APIStatusError as e:
            return c["id"], {"filtros": None, "erro": f"{e.status_code}: {e.message}", "segundos": 0,
                             "custo_usd": 0}
        except anthropic.APIConnectionError as e:
            return c["id"], {"filtros": None, "erro": f"conexão: {e}", "segundos": 0, "custo_usd": 0}

    # A primeira busca roda sozinha para gravar o prompt no cache; as outras aproveitam.
    resultados = [uma(faltando[0])]
    if resultados[0][1]["erro"] and resultados[0][1]["custo_usd"] == 0:
        print("  erro na primeira chamada, parando:", resultados[0][1]["erro"])
        sys.exit(1)
    with ThreadPoolExecutor(4) as pool:
        resultados += list(pool.map(uma, faltando[1:]))

    for i, r in resultados:
        salvas[str(i)] = r
        if r["erro"]:
            print(f"  busca {i}: {r['erro']}")
    RESPOSTAS.mkdir(exist_ok=True)
    arquivo.write_text(json.dumps(salvas, ensure_ascii=False, indent=1), encoding="utf-8")
    return salvas


def main():
    so_pontuar = "--pontuar" in sys.argv
    resumos = []
    for config in CONFIGURACOES:
        arquivo = RESPOSTAS / f"{config['modelo']}_{config['esforco']}.json"
        if so_pontuar:
            if not arquivo.exists():
                continue
            respostas = json.loads(arquivo.read_text(encoding="utf-8"))
        else:
            respostas = rodar(config)
        if len(respostas) < len(CONSULTAS):
            continue
        resumos.append(resumir(config, respostas))

    print(f"\n{'configuração':34s} {'exatas':>7s} {'pedidos':>8s} {'corretos':>9s} {'tempo':>6s} {'US$/1000':>9s}")
    for r in resumos:
        print(f"{r['nome']:34s} {r['buscas_exatas']:7.0%} {r['campos_pedidos_atendidos']:8.0%} "
              f"{r['campos_preenchidos_corretos']:9.0%} {r['segundos_mediana']:5.1f}s "
              f"{r['custo_por_mil_buscas_usd']:9.2f}")
    print(f"\ncusto total desta avaliação: US$ {sum(r['custo_total_usd'] for r in resumos):.2f}")

    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    consultas = [{"id": c["id"], "texto": c["texto"], "categoria": c["categoria"],
                  "esperado": {**VAZIO, **c["esperado"]}, "aceita": c.get("aceita", {}),
                  "bairros_aceitos": c.get("bairros_aceitos", [])} for c in CONSULTAS]
    SAIDA.write_text(json.dumps({"consultas": consultas, "configuracoes": resumos, "prompt": SISTEMA},
                                ensure_ascii=False, indent=1), encoding="utf-8")
    print("salvo", SAIDA)


if __name__ == "__main__":
    main()
