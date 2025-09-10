import os
import pandas as pd
from datetime import datetime, timedelta
from supabase import create_client, Client
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score
import telegram

SUPABASE_URL = "https://xozohyhhynouczenrggw.supabase.co    " # Sesuai gambar Anda
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Inhvem9oeWhoeW5vdWN6ZW5yZ2d3Iiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImlhdCI6MTc1NzMwMzYxNSwiZXhwIjoyMDcyODc5NjE1fQ.NlN1_Y58KUIMoB8r3N6hz9fsYMT1wympWuKKsvY2ihw"

TELEGRAM_BOT_TOKEN = "8398008932:AAE-Q7AQNP5udTIPwNjZyry-8_ucLrft8GY"
# Anda bisa membuat channel khusus dan menambahkan bot ke sana untuk mengirim notifikasi/promo
# Dapatkan chat_id dengan mengirim pesan ke bot @userinfobot
TELEGRAM_CHAT_ID = "8398008932" # Bisa juga chat_id per pelanggan jika Anda punya datanya

# Inisialisasi koneksi ke Supabase dan Telegram
try:
    supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
    bot = telegram.Bot(token=TELEGRAM_BOT_TOKEN)
    print("Koneksi ke Supabase dan Telegram berhasil.")
except Exception as e:
    print(f"Gagal melakukan koneksi awal: {e}")
    exit()

# --- FUNGSI UTAMA ---

def fetch_data_from_supabase(table_name="voucher_data"):
    """Mengambil semua data dari tabel di Supabase."""
    try:
        response = supabase.table(table_name).select("*").execute()
        if response.data:
            df = pd.DataFrame(response.data)
            print(f"Berhasil mengambil {len(df)} baris data dari tabel '{table_name}'.")
            # Konversi tipe data kolom tanggal
            df['created_at'] = pd.to_datetime(df['created_at'])
            return df
        else:
            print("Tidak ada data yang ditemukan di Supabase.")
            return pd.DataFrame()
    except Exception as e:
        print(f"Error saat mengambil data dari Supabase: {e}")
        return pd.DataFrame()

def engineer_features(df):
    """Mengubah data transaksi menjadi profil perilaku per pelanggan."""
    if df.empty:
        return pd.DataFrame()
    
    # Asumsikan hari ini adalah tanggal terakhir data masuk + 1 hari untuk simulasi
    today = df['created_at'].max() + timedelta(days=1)
    
    # Kita akan membuat profil per pelanggan berdasarkan nomor HP
    # Agregasi data
    customer_df = df.groupby('nomor_hp').agg(
        kunjungan_terakhir=pd.NamedAgg(column='created_at', aggfunc='max'),
        jumlah_kunjungan=pd.NamedAgg(column='id', aggfunc='count'),
        total_item_dipesan=pd.NamedAgg(column='jumlah', aggfunc='sum'),
        nama_lengkap=pd.NamedAgg(column='nama_lengkap', aggfunc='first') # Ambil nama pertama yang muncul
    ).reset_index()

    # Feature Engineering
    customer_df['hari_sejak_kunjungan_terakhir'] = (today - customer_df['kunjungan_terakhir']).dt.days
    
    # --- DEFINISI CHURN (Langkah Paling Penting!) ---
    # Aturan: Pelanggan dianggap churn jika tidak berkunjung lebih dari 30 hari
    churn_threshold_days = 30
    customer_df['is_churn'] = customer_df['hari_sejak_kunjungan_terakhir'] > churn_threshold_days
    
    print("Feature engineering selesai.")
    print(customer_df.head())
    
    return customer_df

def train_churn_model(customer_df):
    """Melatih model ML untuk memprediksi churn."""
    if customer_df.empty or len(customer_df) < 10:
        print("Data tidak cukup untuk melatih model.")
        return None, None
        
    # Pilih fitur untuk melatih model
    features = ['jumlah_kunjungan', 'total_item_dipesan', 'hari_sejak_kunjungan_terakhir']
    target = 'is_churn'

    X = customer_df[features]
    y = customer_df[target]

    # Bagi data untuk training dan testing
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
    
    # Pilih model (Random Forest bagus karena cukup kuat)
    model = RandomForestClassifier(n_estimators=100, random_state=42, class_weight='balanced')
    model.fit(X_train, y_train)
    
    # Evaluasi model (opsional, tapi bagus untuk diketahui)
    y_pred = model.predict(X_test)
    accuracy = accuracy_score(y_test, y_pred)
    print(f"Model berhasil dilatih dengan akurasi di data tes: {accuracy:.2f}")
    
    return model, features

def predict_and_update(model, features, all_customers_df):
    """Membuat prediksi dan mengupdate hasilnya ke Supabase."""
    if model is None or all_customers_df.empty:
        print("Tidak ada model atau data untuk membuat prediksi.")
        return None

    # Gunakan semua data pelanggan untuk prediksi
    X_all = all_customers_df[features]
    
    # Prediksi probabilitas churn (churn_score)
    churn_probabilities = model.predict_proba(X_all)[:, 1] # Ambil probabilitas untuk kelas 'True'
    # Prediksi status churn (is_churn)
    churn_predictions = model.predict(X_all)
    
    all_customers_df['predicted_churn_score'] = churn_probabilities
    all_customers_df['predicted_is_churn'] = churn_predictions
    
    print("Prediksi selesai. Memulai update ke Supabase...")
    
    # Proses update data ke Supabase satu per satu
    update_count = 0
    for index, row in all_customers_df.iterrows():
        try:
            # Kita update berdasarkan nomor_hp sebagai primary key pelanggan
            supabase.table("data_pelanggan").update({
                'churn_score': row['predicted_churn_score'],
                'is_churn': bool(row['predicted_is_churn']) # Pastikan tipe datanya boolean
            }).eq('nomor_hp', row['nomor_hp']).execute()
            update_count += 1
        except Exception as e:
            print(f"Gagal mengupdate data untuk {row['nomor_hp']}: {e}")
            
    print(f"Berhasil mengupdate {update_count} data pelanggan di Supabase.")
    return all_customers_df


async def send_personalized_promo(customers_at_risk):
    """Mengirim promo via Telegram ke pelanggan yang berisiko churn."""
    if customers_at_risk.empty:
        print("Tidak ada pelanggan yang berisiko churn saat ini. Tidak ada promo yang dikirim.")
        return

    print(f"Menemukan {len(customers_at_risk)} pelanggan berisiko churn. Mengirim promo...")
    
    for index, row in customers_at_risk.iterrows():
        nama = row['nama_lengkap']
        visit_count = row['jumlah_kunjungan']
        
        # Logika personalisasi promo
        if visit_count >= 3:
            diskon = "20%"
            pesan = (
                f"Halo pelanggan setia, {nama}! 👋\n\n"
                f"Kami kangen nih sama kamu. Sudah lama tidak mampir ke Soto kami.\n"
                f"Khusus untukmu, dapatkan *DISKON {diskon}* untuk kunjungan berikutnya! Cukup tunjukkan pesan ini.\n\n"
                f"Kami tunggu ya!"
            )
        else:
            diskon = "10%"
            pesan = (
                f"Halo {nama}! 👋\n\n"
                f"Gimana kabarnya? Ada promo soto spesial nih buat kamu.\n"
                f"Dapatkan *DISKON {diskon}* di pesananmu selanjutnya. Jangan sampai kelewatan ya!\n\n"
                f"Ditunggu kedatangannya!"
            )
        
        try:
            # Kirim pesan. Untuk aplikasi nyata, Anda perlu mapping nomor_hp ke chat_id telegram
            # Untuk sekarang, kita kirim ke satu chat_id admin sebagai contoh
            await bot.send_message(chat_id=TELEGRAM_CHAT_ID, text=pesan, parse_mode='Markdown')
            print(f"Pesan promo berhasil dikirim ke {nama} (simulasi).")
        except Exception as e:
            print(f"Gagal mengirim pesan ke {nama}: {e}")

# --- ORKESTRASI KESELURUHAN PROSES ---
def main():
    """Fungsi utama untuk menjalankan seluruh pipeline."""
    print("--- Memulai Pipeline Prediksi Churn ---")
    
    # 1. Ambil data
    raw_data_df = fetch_data_from_supabase()
    
    if raw_data_df.empty:
        print("Proses dihentikan karena tidak ada data.")
        return
        
    # 2. Lakukan feature engineering
    customer_profile_df = engineer_features(raw_data_df)
    
    # 3. Latih model
    model, features = train_churn_model(customer_profile_df)
    
    # 4. Buat prediksi dan update ke Supabase
    customers_with_predictions = predict_and_update(model, features, customer_profile_df)
    
    if customers_with_predictions is not None:
        # 5. Identifikasi pelanggan untuk diberi promo
        # Aturan: Kirim promo jika skor churn > 0.6 (ambang batas bisa disesuaikan)
        promo_candidates = customers_with_predictions[customers_with_predictions['predicted_churn_score'] > 0.6]
        
        # 6. Kirim promo
        # Menggunakan asyncio untuk menjalankan fungsi async
        import asyncio
        asyncio.run(send_personalized_promo(promo_candidates))

    print("--- Pipeline Selesai ---")


if __name__ == "__main__":
    main()