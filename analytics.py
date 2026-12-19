"""Restaurant sales analytics and seven-day product demand forecasts."""

import io
from collections.abc import Sequence

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error


COLUMNS = ["satis_id", "tarih", "urun", "adet", "birim_fiyat"]
FEATURES = ["Dünkü satış", "7 gün önceki satış", "14 gün önceki satış",
            "Son 7 gün ortalaması", "Son 14 gün ortalaması", "Haftanın günü (sin)", "Haftanın günü (cos)"]
MIN_DAYS = 56
HORIZON = 7


def clean_csv(text: str):
    try:
        raw = pd.read_csv(io.StringIO(text.lstrip("\ufeff")), sep=None, engine="python", dtype=str)
    except (ValueError, pd.errors.ParserError, pd.errors.EmptyDataError) as exc:
        raise ValueError("CSV dosyası okunamadı. Örnek dosyanın sütunlarını kontrol edin.") from exc
    raw.columns = raw.columns.str.strip()
    if not set(COLUMNS).issubset(raw.columns):
        raise ValueError("Gerekli sütunlar: " + ", ".join(COLUMNS))
    if len(raw) > 100000:
        raise ValueError("En fazla 100.000 satış kaydı yüklenebilir.")
    data = raw[COLUMNS].copy()
    for column in ["satis_id", "urun"]:
        data[column] = data[column].str.strip()
    data["tarih"] = pd.to_datetime(data["tarih"], format="%Y-%m-%d", errors="coerce")
    for column in ["adet", "birim_fiyat"]:
        data[column] = pd.to_numeric(data[column], errors="coerce")
    valid = (
        data["satis_id"].notna() & data["satis_id"].ne("") &
        data["urun"].notna() & data["urun"].ne("") & data["urun"].str.len().le(120) &
        data["tarih"].notna() & data["adet"].notna() & data["birim_fiyat"].notna() &
        np.isfinite(data["adet"]) & np.isfinite(data["birim_fiyat"]) &
        data["adet"].between(1, 100000) & (data["adet"] % 1 == 0) &
        data["birim_fiyat"].between(0, 1000000)
    ).fillna(False)
    invalid = int((~valid).sum())
    data = data.loc[valid].copy()
    before = len(data)
    data = data.drop_duplicates(subset=COLUMNS)
    duplicates = before - len(data)
    conflicts = data["satis_id"].duplicated(keep=False)
    conflicting = int(conflicts.sum())
    data = data.loc[~conflicts].copy()
    if data.empty:
        raise ValueError("Analiz için geçerli satış kaydı bulunamadı.")
    if (data["tarih"].max() - data["tarih"].min()).days > 1095:
        raise ValueError("Tek analizde en fazla üç yıllık tarih aralığı kullanılabilir.")
    data["adet"] = data["adet"].astype("int64")
    data["birim_fiyat"] = data["birim_fiyat"].round(2)
    data["ciro"] = (data["adet"] * data["birim_fiyat"]).round(2)
    data = data.sort_values(["tarih", "satis_id"]).reset_index(drop=True)
    return data, {"raw": len(raw), "valid": len(data), "invalid": invalid, "duplicates": duplicates,
                  "conflicts": conflicting}


def daily_quantity(data: pd.DataFrame, product: str | None = None) -> pd.Series:
    dates = pd.date_range(data["tarih"].min(), data["tarih"].max(), freq="D")
    selected = data if product is None else data[data["urun"] == product]
    return selected.groupby("tarih")["adet"].sum().reindex(dates, fill_value=0).astype(float)


def features(history: Sequence[float], day: pd.Timestamp):
    angle = day.dayofweek * 2 * np.pi / 7
    return [history[-1], history[-7], history[-14], float(np.mean(history[-7:])),
            float(np.mean(history[-14:])), float(np.sin(angle)), float(np.cos(angle))]


def train(series: pd.Series):
    values = series.to_numpy(dtype=float)
    x = [features(values[:index], series.index[index]) for index in range(14, len(values))]
    model = RandomForestRegressor(n_estimators=100, max_depth=8, min_samples_leaf=2,
                                  random_state=42, n_jobs=1)
    model.fit(x, values[14:])
    return model


def predict(model, history: pd.Series, days: int):
    values = history.astype(float).tolist()
    result = []
    for step in range(1, days + 1):
        day = history.index[-1] + pd.Timedelta(days=step)
        amount = max(0.0, float(model.predict([features(values, day)])[0]))
        result.append(amount)
        values.append(amount)
    return np.asarray(result)


def weekly_baseline(history: pd.Series, days: int):
    return np.resize(history.to_numpy(dtype=float)[-7:], days)


def score(actual, predicted):
    return {"mae": round(float(mean_absolute_error(actual, predicted)), 2),
            "rmse": round(float(np.sqrt(mean_squared_error(actual, predicted))), 2)}


def forecast(series: pd.Series):
    if len(series) < MIN_DAYS:
        return {"available": False, "message": f"Tahmin için en az {MIN_DAYS} takvim günü gerekir.",
                "days": len(series)}
    if series.sum() == 0:
        return {"available": False, "message": "Seçilen ürün için satış kaydı yok.", "days": len(series)}
    split = len(series) - 14
    holdout = []
    actual_values, model_values, baseline_values = [], [], []
    for start in range(split, len(series), HORIZON):
        history = series.iloc[:start]
        actual = series.iloc[start:start + HORIZON]
        model = predict(train(history), history, len(actual))
        baseline = weekly_baseline(history, len(actual))
        actual_values.extend(actual.tolist())
        model_values.extend(model.tolist())
        baseline_values.extend(baseline.tolist())
        for date, real, estimate, simple in zip(actual.index, actual, model, baseline):
            holdout.append({"date": date.strftime("%Y-%m-%d"), "actual": round(float(real), 1),
                            "model": round(float(estimate), 1), "baseline": round(float(simple), 1)})
    model_score = score(actual_values, model_values)
    baseline_score = score(actual_values, baseline_values)
    winner = "random_forest" if mean_absolute_error(actual_values, model_values) <= mean_absolute_error(actual_values, baseline_values) else "weekly_baseline"
    final_model = train(series)
    estimates = predict(final_model, series, HORIZON)
    baseline = weekly_baseline(series, HORIZON)
    future = []
    for index, (estimate, simple) in enumerate(zip(estimates, baseline), 1):
        date = series.index[-1] + pd.Timedelta(days=index)
        future.append({"date": date.strftime("%Y-%m-%d"), "model": round(float(estimate), 1),
                       "baseline": round(float(simple), 1),
                       "amount": max(0, int(np.rint(estimate if winner == "random_forest" else simple)))})
    importance = sorted(zip(FEATURES, final_model.feature_importances_), key=lambda pair: pair[1], reverse=True)
    return {"available": True, "days": len(series), "train_days": split, "test_days": 14,
            "model": model_score, "baseline": baseline_score, "winner": winner, "holdout": holdout,
            "future": future, "importance": [{"name": name, "value": round(float(value) * 100, 1)} for name, value in importance],
            "history": [{"date": date.strftime("%Y-%m-%d"), "quantity": int(value)} for date, value in series.tail(56).items()]}


def analyze(text: str, product: str | None = None):
    data, quality = clean_csv(text)
    products = data.groupby("urun", as_index=False).agg(quantity=("adet", "sum"), revenue=("ciro", "sum"))
    products = products.sort_values(["quantity", "urun"], ascending=[False, True])
    product_names = products["urun"].tolist()
    if product is not None and product not in product_names:
        raise ValueError("Seçilen ürün veri setinde bulunamadı.")
    dates = pd.date_range(data["tarih"].min(), data["tarih"].max(), freq="D")
    daily = data.groupby("tarih").agg(quantity=("adet", "sum"), revenue=("ciro", "sum")).reindex(dates, fill_value=0)
    missing_days = int(len(dates) - data["tarih"].nunique())
    weekdays = daily.groupby(daily.index.dayofweek)["quantity"].mean().reindex(range(7), fill_value=0)
    weekday_names = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
    return {
        "quality": quality,
        "metrics": {"revenue": round(float(data["ciro"].sum()), 2), "quantity": int(data["adet"].sum()),
                    "days": len(dates), "product_count": len(products), "daily_average": round(float(daily["quantity"].mean()), 1),
                    "missing_days": missing_days, "start": dates[0].strftime("%Y-%m-%d"),
                    "end": dates[-1].strftime("%Y-%m-%d")},
        "products": [{"name": item.urun, "quantity": int(item.quantity), "revenue": round(float(item.revenue), 2)}
                     for item in products.itertuples()],
        "daily": [{"date": date.strftime("%Y-%m-%d"), "quantity": int(row.quantity), "revenue": round(float(row.revenue), 2)}
                  for date, row in daily.iterrows()],
        "weekdays": [{"name": name, "quantity": round(float(value), 1)} for name, value in zip(weekday_names, weekdays)],
        "selected_product": product,
        "forecast": forecast(daily_quantity(data, product)),
    }
