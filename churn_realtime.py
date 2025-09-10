# churn_realtime.py
from supabase import create_client, Client
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
import time

# --- Supabase connection ---
url = "https://xozohyhhynouczenrggw.supabase.co"
key = "process.env.SUPABASE_KEY"
supabase: Client = create_client(url, key)

# --- Dummy model training dari data Supabase ---
def train_model(customers):
    if not customers:
        return None, None  # jika belum ada data
    # Convert ke list of dict ke DataFrame
    import pandas as pd
    df = pd.DataFrame(customers)

    # Encode menu_yang_dipesan
    le = LabelEncoder()
    df['menu_encoded'] = le.fit_transform(df['menu_yang_dipesan'])

    X = df[['jumlah', 'menu_encoded']]
    y = df['is_churn'].fillna(0)  # jika belum ada is_churn
    clf = RandomForestClassifier(n_estimators=100, random_state=42)
    clf.fit(X, y)
    return clf, le

# --- Function churn score & is_churn ---
def calculate_churn_score(clf, le, customer):
    menu_encoded = le.transform([customer['menu_yang_dipesan']])
    features = [[customer['jumlah'], menu_encoded[0]]]
    score = clf.predict_proba(features)[0][1]
    return score

def determine_is_churn(score, threshold=0.7):
    return score >= threshold

# --- Realtime polling loop ---
processed_ids = set()
while True:
    result = supabase.table('customers').select('*').execute()
    customers = result.data

    # Train/update model setiap polling
    clf, le = train_model(customers)
    if clf is None:
        print("Belum ada data customer")
        time.sleep(5)
        continue

    for c in customers:
        if c['id'] in processed_ids:
            continue
        churn_score = calculate_churn_score(clf, le, c)
        is_churn = determine_is_churn(churn_score)
        supabase.table('customers').update({
            'churn_score': churn_score,
            'is_churn': is_churn
        }).eq('id', c['id']).execute()
        print(f"Updated {c['nama_lengkap']} | score: {churn_score:.2f} | churn: {is_churn}")
        processed_ids.add(c['id'])
    time.sleep(5)  # polling setiap 5 detik
