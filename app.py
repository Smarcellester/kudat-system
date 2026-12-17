import streamlit as st
import sqlite3
import pandas as pd

STAFF = {"admin": "kudat2026", "staff1": "kudat123"}
st.title("Sistem Pengundi Kudat - Team Sah")

if "login" not in st.session_state:
    st.session_state.login = False
if not st.session_state.login:
    user = st.text_input("Username Staff")
    pw = st.text_input("Password", type="password")
    if st.button("Login"):
        if user in STAFF and STAFF[user] == pw:
            st.session_state.login = True
            st.session_state.user = user
            st.rerun()
        else:
            st.error("Salah username / password")
    st.stop()

conn = sqlite3.connect("kudat.db", check_same_thread=False)

# --- LIHAT SEMUA TABLE YANG ADA ---
tables = pd.read_sql("SELECT name FROM sqlite_master WHERE type='table'", conn)["name"].tolist()
# Buang table sistem
tables = [t for t in tables if t != "sqlite_sequence"]

st.sidebar.header("Pengurusan Table")
# TAMBAH TABLE BARU
nama_table_baru = st.sidebar.text_input("Nama Table Baru, contoh: bengkoka")
if st.sidebar.button("Tambah Table"):
    if nama_table_baru and nama_table_baru not in tables:
        conn.execute(f"""CREATE TABLE {nama_table_baru} (
            nokp TEXT PRIMARY KEY, nama TEXT, dun TEXT, dm TEXT,
            telefon TEXT, status TEXT, catatan TEXT)""")
        conn.commit()
        st.sidebar.success(f"Table {nama_table_baru} berjaya dibuat")
        st.rerun()
    else:
        st.sidebar.error("Nama sudah ada / kosong")

# PILIH TABLE MANA MAU KERJA
if len(tables) == 0:
    st.warning("Belum ada table. Buat table baru di sidebar kiri dulu, contoh: kudat")
    st.stop()

table_pilih = st.sidebar.selectbox("Pilih Table Yang Mau Dibuka", tables)
st.write(f"Buka Table: **{table_pilih}** | Login sebagai: {st.session_state.user}")

# DELETE TABLE
if st.sidebar.button(f"Delete Table {table_pilih}", type="primary"):
    # Double confirm
    if st.sidebar.checkbox(f"Saya confirm mau delete {table_pilih}"):
        conn.execute(f"DROP TABLE {table_pilih}")
        conn.commit()
        st.sidebar.warning(f"Table {table_pilih} sudah dipadam")
        st.rerun()

# --- IMPORT EXCEL / CSV TERUS ---
st.header("1. Import Excel / CSV")
upload = st.file_uploader("Upload fail Excel dari PDF tadi", type=["xlsx", "csv"])
if upload:
    if upload.name.endswith(".csv"):
        df_import = pd.read_csv(upload, dtype=str)
    else:
        df_import = pd.read_excel(upload, dtype=str)
    
    st.write("Preview 5 baris pertama:")
    st.dataframe(df_import.head())
    st.write(f"Column yang dikesan: {list(df_import.columns)}")
    
    # Kau kena pastikan column dalam Excel sama macam ni:
    # nama, nokp, dun, dm, telefon, status, catatan
    if st.button("Import Masuk Database"):
        # Bersihkan NoKP - buang - dan space
        df_import.columns = [c.lower().strip() for c in df_import.columns]
        # Kalau column Excel kau nama lain, rename di sini
        # Contoh: kalau column kau "NO. KP" tukar jadi "nokp"
        df_import = df_import.rename(columns={"no. kp": "nokp", "no kp": "nokp", "nama penuh": "nama", "no. telefon": "telefon", "no telefon": "telefon", "telefon / hp": "telefon"})
        
        # Buang yang double dalam fail tu sendiri, ikut nokp
        sebelum = len(df_import)
        df_import = df_import.drop_duplicates(subset=["nokp"], keep="first")
        st.info(f"Dalam Excel ada {sebelum} baris, lepas buang double jadi {len(df_import)} baris")
        
        # Masuk dalam table, kalau nokp sudah ada, dia akan skip / update
        try:
            df_import.to_sql(table_pilih, conn, if_exists="append", index=False)
            conn.commit()
            st.success(f"Berjaya import {len(df_import)} orang masuk table {table_pilih}")
        except Exception as e:
            st.error(f"Ada NoKP yang sudah ada dalam database. Sistem tolak yang double tu. Error: {e}")
            st.info("Tips: Kalau mau update yang lama, delete dulu table tu, lepas tu import balik yang baru.")

# --- CARI / EDIT / DELETE PENGUNDI ---
st.header("2. Cari, Edit, Delete Pengundi")
cari = st.text_input("Cari Nama / NoKP")
df = pd.read_sql(f"SELECT * FROM {table_pilih}", conn)
if cari:
    df = df[df["nama"].str.contains(cari, case=False, na=False) | df["nokp"].str.contains(cari, na=False)]
st.dataframe(df, use_container_width=True)
st.write(f"Jumlah dalam table ni: {len(df)} orang")

# TAMBAH SATU-SATU
with st.expander("Tambah Pengundi Baru Satu-Satu"):
    with st.form("tambah"):
        nama = st.text_input("Nama")
        nokp = st.text_input("NoKP 12 digit tanpa -")
        dun = st.text_input("DUN")
        dm = st.text_input("DM / Lokaliti")
        tel = st.text_input("Telefon")
        status = st.selectbox("Status", ["Belum Dihubungi", "Sudah Dihubungi", "Sokong", "Belum Pasti", "Tidak Sokong", "Perlu Pengangkutan"])
        catatan = st.text_area("Catatan Lawatan")
        if st.form_submit_button("Simpan"):
            try:
                conn.execute(f"INSERT INTO {table_pilih} VALUES (?,?,?,?,?,?,?)", (nokp, nama, dun, dm, tel, status, catatan))
                conn.commit()
                st.success("Berjaya tambah")
                st.rerun()
            except:
                st.error("NoKP ni SUDAH ADA. Double, tidak boleh simpan.")

# EDIT / DELETE
if len(df) > 0:
    pilih = st.selectbox("Pilih NoKP untuk Edit / Delete", df["nokp"].tolist())
    data = df[df["nokp"]==pilih].iloc[0]
    with st.form("edit"):
        nama2 = st.text_input("Nama", data["nama"])
        tel2 = st.text_input("Telefon", data["telefon"])
        status2 = st.selectbox("Status Baru", ["Belum Dihubungi", "Sudah Dihubungi", "Sokong", "Belum Pasti", "Tidak Sokong", "Perlu Pengangkutan"])
        catat2 = st.text_area("Catatan", data["catatan"])
        c1, c2 = st.columns(2)
        if c1.form_submit_button("Update"):
            conn.execute(f"UPDATE {table_pilih} SET nama=?, telefon=?, status=?, catatan=? WHERE nokp=?", (nama2, tel2, status2, catat2, pilih))
            conn.commit()
            st.success("Dikemaskini")
            st.rerun()
        if c2.form_submit_button("Delete Orang Ni"):
            conn.execute(f"DELETE FROM {table_pilih} WHERE nokp=?", (pilih,))
            conn.commit()
            st.warning("Sudah dipadam")
            st.rerun()

# EXPORT BALIK JADI EXCEL
if st.button("Export Table Ni Jadi Excel"):
    df_all = pd.read_sql(f"SELECT * FROM {table_pilih}", conn)
    df_all.to_excel(f"{table_pilih}_export.xlsx", index=False)
    st.success(f"Sudah export jadi {table_pilih}_export.xlsx - boleh download di Files")