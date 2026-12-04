"""
Treina os modelos de preço de apartamentos em São Paulo (aluguel e venda),
compara com baselines e exporta o modelo final em JSON para rodar no navegador.

Uso:  python train.py
Saídas: docs/model.json  (modelo + metadados usados pela página)
        docs/metrics.json (métricas mostradas na página e no README)
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.inspection import permutation_importance
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_absolute_percentage_error, r2_score
from sklearn.model_selection import KFold, train_test_split

ROOT = Path(__file__).parent
DATA = ROOT / "data" / "sao-paulo-properties-april-2019.csv"
OUT = ROOT / "docs"
SEED = 42

BINARY = ["Elevator", "Furnished", "Swimming Pool", "New"]
NUMERIC = ["Size", "Rooms", "Toilets", "Suites", "Parking"]
FEATURES = NUMERIC + BINARY + ["district_te", "district_lat", "district_lon"]
LABELS = {
    "Size": "Área (m²)", "Rooms": "Quartos", "Toilets": "Banheiros", "Suites": "Suítes",
    "Parking": "Vagas", "Elevator": "Elevador", "Furnished": "Mobiliado",
    "Swimming Pool": "Piscina", "New": "Imóvel novo", "district_te": "Bairro (preço típico)",
    "district_lat": "Bairro (latitude)", "district_lon": "Bairro (longitude)",
}


def load() -> pd.DataFrame:
    df = pd.read_csv(DATA)
    n0 = len(df)
    df["District"] = df["District"].str.replace("/São Paulo", "", regex=False).str.strip()
    df = df.drop_duplicates()
    df = df[(df["Size"] >= 15) & (df["Size"] <= 600) & (df["Price"] > 0)]
    df["ppm2"] = df["Price"] / df["Size"]
    # remove anúncios com preço/m² absurdo (erros de digitação) por tipo de negociação
    keep = []
    for _, g in df.groupby("Negotiation Type"):
        lo, hi = g["ppm2"].quantile([0.01, 0.99])
        keep.append(g[(g["ppm2"] >= lo) & (g["ppm2"] <= hi)])
    df = pd.concat(keep)
    print(f"Linhas: {n0} -> {len(df)} após limpeza")
    return df


def district_stats(train: pd.DataFrame, smoothing: float = 20.0) -> dict:
    """Target encoding suavizado: log(preço/m²) médio por bairro, puxado para a média geral
    quando o bairro tem poucos anúncios. Também guarda o centro geográfico do bairro."""
    y = np.log(train["ppm2"])
    global_mean = y.mean()
    stats = {}
    for d, g in train.groupby("District"):
        yd = np.log(g["ppm2"])
        n = len(g)
        te = (yd.sum() + smoothing * global_mean) / (n + smoothing)
        coords = g[(g["Latitude"] < -23) & (g["Latitude"] > -24.1) & (g["Longitude"] < -46.3) & (g["Longitude"] > -47)]
        lat = coords["Latitude"].median() if len(coords) else np.nan
        lon = coords["Longitude"].median() if len(coords) else np.nan
        stats[d] = {"te": float(te), "lat": float(lat), "lon": float(lon), "n": int(n),
                    "median_ppm2": float(g["ppm2"].median())}
    lat_fill = np.nanmedian([s["lat"] for s in stats.values()])
    lon_fill = np.nanmedian([s["lon"] for s in stats.values()])
    for s in stats.values():
        if np.isnan(s["lat"]):
            s["lat"], s["lon"] = float(lat_fill), float(lon_fill)
    return {"districts": stats, "global_te": float(global_mean),
            "fill_lat": float(lat_fill), "fill_lon": float(lon_fill)}


def featurize(df: pd.DataFrame, st: dict) -> pd.DataFrame:
    X = df[NUMERIC + BINARY].astype(float).copy()
    d = df["District"].map(st["districts"])
    X["district_te"] = d.map(lambda s: s["te"] if isinstance(s, dict) else st["global_te"])
    X["district_lat"] = d.map(lambda s: s["lat"] if isinstance(s, dict) else st["fill_lat"])
    X["district_lon"] = d.map(lambda s: s["lon"] if isinstance(s, dict) else st["fill_lon"])
    return X[FEATURES]


def oof_target_encoding(train: pd.DataFrame) -> pd.DataFrame:
    """Para o treino, o encoding de cada linha vem de folds que não a contêm (evita vazamento)."""
    X = pd.DataFrame(index=train.index, columns=FEATURES, dtype=float)
    for tr_idx, va_idx in KFold(5, shuffle=True, random_state=SEED).split(train):
        st = district_stats(train.iloc[tr_idx])
        X.iloc[va_idx] = featurize(train.iloc[va_idx], st).values
    return X


def metrics(y_true, y_pred) -> dict:
    return {
        "mae": float(mean_absolute_error(y_true, y_pred)),
        "mape": float(mean_absolute_percentage_error(y_true, y_pred)),
        "median_ape": float(np.median(np.abs(y_pred - y_true) / y_true)),
        "r2": float(r2_score(y_true, y_pred)),
        "within_15pct": float(np.mean(np.abs(y_pred - y_true) / y_true <= 0.15)),
    }


def export_gbr(model: GradientBoostingRegressor) -> dict:
    trees = []
    for est in model.estimators_[:, 0]:
        t = est.tree_
        trees.append({
            "f": t.feature.tolist(),
            "t": [round(float(v), 6) for v in t.threshold],
            "l": t.children_left.tolist(),
            "r": t.children_right.tolist(),
            "v": [round(float(v), 6) for v in t.value[:, 0, 0]],
        })
    return {"init": float(model.init_.constant_[0][0]), "lr": model.learning_rate, "trees": trees}


def run(df: pd.DataFrame, kind: str) -> tuple[dict, dict]:
    data = df[df["Negotiation Type"] == kind].copy()
    train, test = train_test_split(data, test_size=0.2, random_state=SEED)
    y_train, y_test = np.log(train["Price"]), test["Price"].values

    st = district_stats(train)
    X_train = oof_target_encoding(train)
    X_test = featurize(test, st)

    results = {}
    # Baseline 1: preço/m² mediano da cidade x área
    city_ppm2 = train["ppm2"].median()
    results["Mediana da cidade (R$/m² × área)"] = metrics(y_test, city_ppm2 * test["Size"].values)
    # Baseline 2: preço/m² mediano do bairro x área (o "método do corretor")
    ppm2_d = test["District"].map(lambda d: st["districts"].get(d, {}).get("median_ppm2", city_ppm2))
    results["Mediana do bairro (R$/m² × área)"] = metrics(y_test, ppm2_d.values * test["Size"].values)
    # Baseline 3: regressão linear em log
    lin_X_tr, lin_X_te = X_train.copy(), X_test.copy()
    lin_X_tr["Size"], lin_X_te["Size"] = np.log(lin_X_tr["Size"]), np.log(lin_X_te["Size"])
    ridge = Ridge(alpha=1.0).fit(lin_X_tr, y_train)
    results["Regressão linear"] = metrics(y_test, np.exp(ridge.predict(lin_X_te)))
    # Modelo final: Gradient Boosting em log(preço)
    gbr = GradientBoostingRegressor(n_estimators=400, learning_rate=0.05, max_depth=4,
                                    subsample=0.8, min_samples_leaf=10, random_state=SEED)
    gbr.fit(X_train, y_train)
    pred = np.exp(gbr.predict(X_test))
    results["Gradient Boosting (modelo final)"] = metrics(y_test, pred)

    imp = permutation_importance(gbr, X_test, np.log(y_test), n_repeats=10, random_state=SEED)
    importance = sorted(
        [{"feature": LABELS[f], "importance": float(m)} for f, m in zip(FEATURES, imp.importances_mean)],
        key=lambda d: -d["importance"],
    )

    # Faixa de incerteza: quantis do erro relativo no teste (log)
    resid = np.log(y_test) - np.log(pred)
    interval = {"lo": float(np.quantile(resid, 0.1)), "hi": float(np.quantile(resid, 0.9))}

    # Modelo exportado: retreina com todos os dados do tipo, encoding fora-do-fold
    st_all = district_stats(data)
    gbr_all = GradientBoostingRegressor(**gbr.get_params()).fit(oof_target_encoding(data), np.log(data["Price"]))

    print(f"\n== {kind} ({len(train)} treino / {len(test)} teste) ==")
    for name, m in results.items():
        print(f"{name:38s} MAE R$ {m['mae']:>12,.0f}  MAPE {m['mape']:.1%}  "
              f"mediana {m['median_ape']:.1%}  R² {m['r2']:.3f}  ±15%: {m['within_15pct']:.0%}")

    model = {"features": FEATURES, "gbr": export_gbr(gbr_all), "stats": st_all, "interval": interval}
    summary = {"n_train": len(train), "n_test": len(test), "results": results, "importance": importance,
               "interval": interval}
    return model, summary


def main():
    OUT.mkdir(exist_ok=True)
    df = load()
    models, summaries = {}, {}
    for kind in ["rent", "sale"]:
        models[kind], summaries[kind] = run(df, kind)
    districts = sorted(set(models["rent"]["stats"]["districts"]) | set(models["sale"]["stats"]["districts"]))
    (OUT / "model.json").write_text(json.dumps({"districts": districts, **models}, separators=(",", ":")),
                                    encoding="utf-8")
    (OUT / "metrics.json").write_text(json.dumps(summaries, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nmodel.json: {(OUT / 'model.json').stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
