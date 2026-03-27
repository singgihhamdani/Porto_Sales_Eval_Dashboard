import streamlit as st
import pandas as pd
import plotly.express as px

# Konfigurasi Halaman (Harus di awal)
st.set_page_config(page_title="Erajaya Sales Dashboard", page_icon="📱", layout="wide")

# Fungsi untuk memuat data (cache digunakan agar aplikasi berjalan lebih cepat)
@st.cache_data
def load_data():
    # Asumsi file yang dibaca adalah file hasil ekspor dari Colab (Sales_Eval_Dashboard.csv)
    # Jika file tersebut belum ada karena notebook belum di-run sampai akhir,
    # kita akan mencoba membaca raw dataset dan melakukan cleaning sederhana di sini
    try:
        df = pd.read_csv("Sales_Eval_Dashboard.csv")
    except FileNotFoundError:
        st.warning("⚠️ File 'Sales_Eval_Dashboard.csv' belum tersedia. Aplikasi ini membaca data dummy kotor sebagai fallback. Silakan ekspor (Run) file asli dari Google Colab Anda terlebih dahulu.")
        df = pd.read_csv("erajaya_sales_dataset.csv")
        # Cleaning minimalis fallback
        df = df.drop_duplicates()
        df['target'] = df.groupby('store')['target'].transform(lambda x: x.fillna(x.mean()))
        df['date'] = pd.to_datetime(df['date'], format='mixed', dayfirst=True)
        df = df[df['sales_qty'] > 0]
        df = df[df['revenue'] < 200000000]
        
    df['date'] = pd.to_datetime(df['date'])
    return df

df = load_data()

# Membuat Header
st.title("📊 Erajaya Sales & Performance Dashboard")
st.markdown("Dashboard Analisis Performa Ritel: Studi Kasus **Apple, Samsung, Xiaomi, dkk.**")
st.divider()

# --- SIDEBAR (FILTER) ---
st.sidebar.header("Filter Data")

# Filter Kota (City)
cities = st.sidebar.multiselect(
    "Pilihan Cabang (Kota):",
    options=df['city'].unique(),
    default=df['city'].unique()
)

# Filter Kanal (Channel)
channels = st.sidebar.multiselect(
    "Pilihan Kanal Penjualan:",
    options=df['channel'].unique(),
    default=df['channel'].unique()
)

# Filter Tanggal (Date Range)
min_date = df['date'].min()
max_date = df['date'].max()
start_date, end_date = st.sidebar.date_input(
    "Rentang Waktu:",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

# Convert start_date and end_date to datetime64[ns] to avoid comparison errors
start_date = pd.to_datetime(start_date)
end_date = pd.to_datetime(end_date)

# Mengaplikasikan filter ke dataframe
df_filtered = df.query(
    "city in @cities & channel in @channels & date >= @start_date & date <= @end_date"
)

# --- METRIC CARDS (KPIs) ---
# Menghitung Metrik Utama
total_revenue = df_filtered['revenue'].sum()
total_target = df_filtered['target'].sum()
achievement_rate = (total_revenue / total_target) * 100 if total_target > 0 else 0

if 'cost' in df_filtered.columns:
    total_profit = (df_filtered['revenue'] - df_filtered['cost']).sum()
    avg_profit_margin = (total_profit / total_revenue) * 100 if total_revenue > 0 else 0
else:
    # Fallback if cost not cleanly available in subset
    avg_profit_margin = 0

col1, col2, col3 = st.columns(3)
with col1:
    st.metric("💰 Total Revenue", f"Rp {total_revenue:,.0f}")
with col2:
    # Memerikan indikator panah (delta) berdasarkan standar 100%
    st.metric("🎯 Target Achievement", f"{achievement_rate:.1f}%", f"{achievement_rate - 100:.1f}% vs Target")
with col3:
    st.metric("📈 Avg Profit Margin", f"{avg_profit_margin:.1f}%")

st.markdown("---")

# --- CHARTS SECTION ---
row1_col1, row1_col2 = st.columns(2)

with row1_col1:
    st.subheader("Tren Penjualan (Revenue) Harian")
    daily_sales = df_filtered.groupby('date')['revenue'].sum().reset_index()
    fig_line = px.line(daily_sales, x='date', y='revenue', 
                       markers=True, line_shape='spline',
                       labels={'revenue':'Revenue (Rp)', 'date':'Tanggal'})
    st.plotly_chart(fig_line, use_container_width=True)

with row1_col2:
    st.subheader("Pencapaian Target per Toko")
    store_sales = df_filtered.groupby('store').agg({'revenue':'sum', 'target':'sum'}).reset_index()
    # Mengubah format (Melt) untuk Plotly Stack/Group bar
    store_melt = pd.melt(store_sales, id_vars=['store'], value_vars=['revenue', 'target'], var_name='Metric', value_name='Amount')
    fig_bar = px.bar(store_melt, x='store', y='Amount', color='Metric', barmode='group',
                     color_discrete_sequence=['#2ca02c', '#d62728'],
                     labels={'Amount':'Nilai (Rp)', 'store':'Nama Toko'})
    st.plotly_chart(fig_bar, use_container_width=True)

row2_col1, row2_col2 = st.columns(2)

with row2_col1:
    st.subheader("Market Share per Brand (Revenue)")
    if 'brand' in df_filtered.columns:
        brand_sales = df_filtered.groupby('brand')['revenue'].sum().reset_index()
        fig_pie = px.pie(brand_sales, values='revenue', names='brand', hole=0.4, 
                         color_discrete_sequence=px.colors.qualitative.Pastel)
        st.plotly_chart(fig_pie, use_container_width=True)
    else:
        st.write("Data merek tidak tersedia.")

with row2_col2:
    st.subheader("🏆 Top 5 Promotor (Sales Person)")
    if 'sales_person' in df_filtered.columns:
        promotor_sales = df_filtered.groupby('sales_person')['revenue'].sum().reset_index().sort_values('revenue', ascending=False).head(5)
        fig_hbar = px.bar(promotor_sales, x='revenue', y='sales_person', orientation='h',
                          color='revenue', color_continuous_scale='Magma',
                          labels={'revenue':'Total Revenue (Rp)', 'sales_person':'Promotor'})
        fig_hbar.update_layout(yaxis={'categoryorder':'total ascending'})
        st.plotly_chart(fig_hbar, use_container_width=True)
    else:
        st.write("Data promotor tidak tersedia.")

st.markdown("---")
st.markdown("💡 *Dashboard Portofolio Data Analyst ini dibangun menggunakan Python dan Streamlit. Model data menyimulasikan transaksi ritel harian.*")
