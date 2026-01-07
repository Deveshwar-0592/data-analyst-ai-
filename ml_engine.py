# ml_engine.py
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor, IsolationForest
from sklearn.cluster import KMeans
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.impute import SimpleImputer
import db

def forecast_time_series(table, date_col, value_col, periods=30, **kwargs):
    q = f"SELECT {date_col}, {value_col} FROM {table} ORDER BY {date_col}"
    d = db.fetch_data(q)
    if len(d) < 20:
        return {"error": "Not enough data"}

    df = pd.DataFrame(d)
    df[date_col] = pd.to_datetime(df[date_col])
    df[value_col] = pd.to_numeric(df[value_col], errors='coerce')
    df = df.dropna()

    df['day_ordinal'] = df[date_col].map(pd.Timestamp.toordinal)
    df['lag_1'] = df[value_col].shift(1)
    df['rolling_mean_7'] = df[value_col].rolling(window=7).mean()
    df = df.dropna()

    X = df[['day_ordinal', 'lag_1', 'rolling_mean_7']]
    y = df[value_col]

    m = RandomForestRegressor(n_estimators=100)
    m.fit(X, y)

    last = df.iloc[-1].copy()
    last_date = df[date_col].max()

    out = []
    for i in range(periods):
        nd = last_date + pd.Timedelta(days=i+1)
        feats = np.array([[nd.toordinal(), last[value_col], last[value_col]]])
        pred = m.predict(feats)[0]
        out.append({"date": nd.strftime("%Y-%m-%d"), "predicted_value": round(pred, 2)})
        last[value_col] = pred
    return out

def detect_multivariate_anomalies(table, columns_list, contamination=0.05, **kwargs):
    cols = ", ".join(columns_list)
    q = f"SELECT rowid, {cols} FROM {table}"
    d = db.fetch_data(q)
    if len(d) < 10:
        return {"error": "Not enough data"}

    df = pd.DataFrame(d)
    f = df[columns_list].apply(pd.to_numeric, errors='coerce')
    f = f.fillna(f.mean())

    iso = IsolationForest(contamination=contamination)
    df['anomaly'] = iso.fit_predict(f)
    a = df[df['anomaly'] == -1]
    return a.drop(columns=['anomaly']).to_dict(orient='records')

def segment_data(table, columns_list, n_clusters=3, **kwargs):
    cols = ", ".join(columns_list)
    q = f"SELECT rowid, {cols} FROM {table}"
    d = db.fetch_data(q)
    if len(d) < n_clusters:
        return {"error": "Not enough data"}

    df = pd.DataFrame(d)
    f = df[columns_list].apply(pd.to_numeric, errors='coerce')
    im = SimpleImputer(strategy='mean')
    f2 = im.fit_transform(f)

    km = KMeans(n_clusters=n_clusters, n_init=10)
    df['cluster'] = km.fit_predict(f2)
    return df.head(200).to_dict(orient='records')

def extract_keywords(table, text_column, top_n=10, **kwargs):
    q = f"SELECT {text_column} FROM {table} WHERE {text_column} IS NOT NULL"
    d = db.fetch_data(q)
    t = [r[text_column] for r in d]
    if not t:
        return {"error": "No text"}

    v = TfidfVectorizer(stop_words='english', max_features=top_n)
    try:
        m = v.fit_transform(t)
        return list(v.get_feature_names_out())
    except:
        return {"error": "fail"}
