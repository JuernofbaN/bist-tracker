"""
XGBoost model eğitim scripti.
Çalıştır: python backend/model/train.py
Tüm BIST100 hisseleri için 3 yıllık geçmiş veri indirir, feature'ları çıkarır,
N günlük getiriye göre etiketler ve modeli kaydeder.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pickle
import numpy as np
import pandas as pd
from xgboost import XGBClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report

from data.fetcher import BIST100_TICKERS, fetch_stock_data
from analysis.ml_model import build_features, save_model

# Kaç günlük sonraki getiriye bakarak etiket üretilecek
FORWARD_DAYS = 10
# Pozitif etiket eşiği: %3 üstü → Al, %-3 altı → Sat, arası → Nötr
BUY_THRESH  =  0.03
SELL_THRESH = -0.03


# N günlük ileriye dönük getiriyi hesaplar, eşiğe göre 0/1/2 etiketi verir
def make_labels(df: pd.DataFrame, forward_days: int) -> pd.Series:
    future_ret = df["close"].shift(-forward_days) / df["close"] - 1
    labels = pd.Series(1, index=df.index)  # varsayılan: Nötr (1)
    labels[future_ret >  BUY_THRESH]  = 2  # Al
    labels[future_ret <  SELL_THRESH] = 0  # Sat
    return labels


# Tek hisse için feature + etiket çifti oluşturur; veri yetersizse None döner
def process_ticker(ticker: str):
    df = fetch_stock_data(ticker, period="3y")
    if df is None or len(df) < 100:
        return None, None

    features = build_features(df)
    labels   = make_labels(df, FORWARD_DAYS).reindex(features.index)

    # Son FORWARD_DAYS satırın etiketi bilinmez — çıkar
    features = features.iloc[:-FORWARD_DAYS]
    labels   = labels.iloc[:-FORWARD_DAYS]

    valid = labels.notna()
    return features[valid], labels[valid]


def main():
    all_X, all_y = [], []

    print(f"[+] {len(BIST100_TICKERS)} hisse için veri indiriliyor…")
    for i, ticker in enumerate(BIST100_TICKERS, 1):
        print(f"  [{i:3}/{len(BIST100_TICKERS)}] {ticker}", end="\r", flush=True)
        X, y = process_ticker(ticker)
        if X is not None and len(X) > 0:
            all_X.append(X)
            all_y.append(y)

    print()

    if not all_X:
        print("[!] Hiç veri toplanamadı, çıkılıyor.")
        return

    X = pd.concat(all_X).values.astype(float)
    y = pd.concat(all_y).values.astype(int)

    print(f"[+] Toplam örnek: {len(X)}  |  Sınıf dağılımı: Sat={np.sum(y==0)} Nötr={np.sum(y==1)} Al={np.sum(y==2)}")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, shuffle=True, random_state=42
    )

    # XGBoost parametreleri — overfitting'e karşı hafif regularizasyon
    model = XGBClassifier(
        n_estimators=400,
        max_depth=5,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        eval_metric="mlogloss",
        random_state=42,
        n_jobs=-1,
    )

    print("[+] Model eğitiliyor…")
    model.fit(
        X_train, y_train,
        eval_set=[(X_test, y_test)],
        verbose=50,
    )

    print("\n[+] Test seti sonuçları:")
    y_pred = model.predict(X_test)
    print(classification_report(y_test, y_pred, target_names=["Sat", "Nötr", "Al"]))

    save_model(model)
    print(f"[+] Model kaydedildi → backend/model/xgboost.pkl")


if __name__ == "__main__":
    main()
