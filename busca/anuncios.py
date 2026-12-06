"""Gera a lista de anúncios da demo, cada um com a estimativa de preço do modelo.

A estimativa de cada anúncio vem de um modelo que NÃO viu aquele anúncio no treino
(validação cruzada em 5 partes). Se usássemos o modelo treinado com todos os anúncios,
ele já conheceria o preço de cada um e quase nada pareceria abaixo do mercado.

Uso: python anuncios.py   (gera docs/busca/anuncios.json)
"""
import json
import sys
from pathlib import Path

import numpy as np
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.model_selection import KFold

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI.parent))
import train  # noqa: E402  (limpeza, encoding dos bairros e parâmetros do projeto original)

SAIDA = AQUI.parent / "docs" / "busca" / "anuncios.json"
PARAMS = dict(n_estimators=400, learning_rate=0.05, max_depth=4, subsample=0.8, min_samples_leaf=10,
              random_state=train.SEED)
COLUNAS = ["tipo", "bairro", "preco", "estimativa", "area", "quartos", "banheiros", "suites", "vagas",
           "elevador", "mobiliado", "piscina", "novo"]


def estimativas_fora_da_amostra(dados):
    previsto = np.empty(len(dados))
    for i_tr, i_te in KFold(5, shuffle=True, random_state=train.SEED).split(dados):
        tr, te = dados.iloc[i_tr], dados.iloc[i_te]
        modelo = GradientBoostingRegressor(**PARAMS).fit(train.oof_target_encoding(tr), np.log(tr["Price"]))
        previsto[i_te] = np.exp(modelo.predict(train.featurize(te, train.district_stats(tr))))
    return previsto


def main():
    df = train.load()
    linhas, faixas = [], {}
    for tipo, nome in [("rent", "aluguel"), ("sale", "venda")]:
        dados = df[df["Negotiation Type"] == tipo].reset_index(drop=True)
        est = estimativas_fora_da_amostra(dados)
        residuo = np.log(dados["Price"].values) - np.log(est)
        lo, hi = np.quantile(residuo, [0.1, 0.9])
        faixas[nome] = {"lo": float(np.exp(lo)), "hi": float(np.exp(hi))}
        abaixo = np.mean(dados["Price"].values < est * np.exp(lo))
        print(f"{nome}: {len(dados)} anúncios, faixa de {np.exp(lo) - 1:+.0%} a {np.exp(hi) - 1:+.0%}, "
              f"{abaixo:.0%} abaixo do mercado")
        numeros = dados[["Price", "Size", "Rooms", "Toilets", "Suites", "Parking", "Elevator", "Furnished",
                         "Swimming Pool", "New"]].astype(int).values.tolist()
        for bairro, e, (preco, *resto) in zip(dados["District"], est, numeros):
            linhas.append([nome, bairro, preco, int(round(e)), *resto])
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    SAIDA.write_text(json.dumps({"colunas": COLUNAS, "faixas": faixas, "anuncios": linhas},
                                ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"salvo {SAIDA} ({SAIDA.stat().st_size / 1e6:.2f} MB)")


if __name__ == "__main__":
    main()
