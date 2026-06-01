import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# 1. Konfigurasi Halaman Dashboard
st.set_page_config(
    page_title="Dashboard Cek-Gula",
    layout="wide"
)

# 2. Fungsi Load & Pra-pemrosesan Data (Menjawab Pertanyaan Bisnis)
@st.cache_data
def load_and_process_data():
    df = pd.read_csv("dataset_nutrisi_lengkap_filled.csv")
    
    # [BQ 3] Kategorisasi Risiko Gula
    # Rendah: <= 10g, Sedang: 10g - 20g, Tinggi: > 20g
    def klasifikasi_risiko(gula):
        if gula <= 10:
            return "Rendah"
        elif gula <= 20:
            return "Sedang"
        else:
            return "Tinggi"
            
    df['Kategori Risiko Gula'] = df['gula_g'].apply(klasifikasi_risiko)
    return df

try:
    df = load_and_process_data()

    # Header Utama
    st.title("Dashboard Analisis Nutrisi Proyek Cek-Gula")
    st.markdown("Dashboard ini dirancang khusus untuk menjawab pertanyaan bisnis terkait kandungan gula, kalori, dan risiko gizi pada jajanan pasar Indonesia.")
    st.markdown("---")

    # SIDEBAR: FILTER & INTERAKTIF (USER FRIENDLY)
    st.sidebar.image("logo.png", width=100) # Ikon pemanis di sidebar
    st.sidebar.title("Cek-Gula App")
    st.sidebar.divider()
    st.sidebar.markdown("Silakan sesuaikan parameter di bawah untuk memfilter data secara *real-time*.")
    st.sidebar.markdown("---")

    # Grouping 1: Pengaturan Batas Gula (Side Quest)
    with st.sidebar.expander("Pengaturan Batas Konsumsi", expanded=True):
        st.markdown("**Ambang Batas Gula Harian**")
        ambang_gula = st.slider(
            "Geser untuk menentukan batas aman (g/porsi):", 
            min_value=10, max_value=50, value=20, step=5,
            help="Standar default adalah 20 gram per porsi. Geser untuk melihat efeknya pada grafik di kanan."
        )
        
    # Grouping 2: Filter Risiko Kesehatan
    with st.sidebar.expander("Filter Tingkat Risiko", expanded=True):
        st.markdown("**Pilih Status Risiko Gula:**")
        
        # Menggunakan checkbox rapi agar user friendly
        risiko_rendah = st.checkbox("🟢 Risiko Rendah (≤ 10g)", value=True)
        risiko_sedang = st.checkbox("🟡 Risiko Sedang (10g - 20g)", value=True)
        risiko_tinggi = st.checkbox("🔴 Risiko Tinggi (> 20g)", value=True)
        
        # Memetakan pilihan checkbox ke list untuk filter dataframe
        pilihan_risiko = []
        if risiko_rendah: pilihan_risiko.append("Rendah")
        if risiko_sedang: pilihan_risiko.append("Sedang")
        if risiko_tinggi: pilihan_risiko.append("Tinggi")

    # Grouping 3: Fitur Pencarian Cepat
    with st.sidebar.expander("Pencarian Spesifik", expanded=False):
        search_query = st.text_input(
            "Cari nama jajanan tertentu:", 
            placeholder="Misal: Kue Lumpur, Wajik...",
            value=""
        )

    # Prosedur Pemfilteran Data Utama 
    # Filter Risiko
    filtered_df = df[df['Kategori Risiko Gula'].isin(pilihan_risiko)]
    # Filter Pencarian (jika ada input)
    if search_query:
        # Jika kolom pencarian diisi, bypass filter checkbox agar mempermudah user menemukan kue
        filtered_df = df[df['nama_makanan'].str.contains(search_query, case=False, na=False)]
    else:
        # Jika kolom pencarian kosong, gunakan filter berdasarkan checkbox risiko
        filtered_df = df[df['Kategori Risiko Gula'].isin(pilihan_risiko)]

    # Pesan validasi jika kolom pencarian kosong DAN user tidak mencentang satu pun risiko
    if not search_query and not pilihan_risiko:
        st.sidebar.warning("⚠️ Silakan pilih minimal satu tingkat risiko gizi atau ketik nama jajanan agar data muncul!")

    # PERTANYAAN BISNIS 1: Analisis Kadar Gula Tinggi
    st.header("1. Analisis Kadar Gula Tinggi")
    st.markdown(f"**Pertanyaan Bisnis:** Jajanan pasar mana yang memiliki kandungan gula tertinggi dan apakah melebihi ambang batas harian yang disarankan ({ambang_gula}g per porsi)?")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        # Highlight jajanan yang lewat ambang batas
        top_sugar = df.nlargest(15, 'gula_g')
        
        # Berikan warna merah jika melewati ambang batas
        fig_sugar = px.bar(
            top_sugar,
            x='gula_g',
            y='nama_makanan',
            orientation='h',
            title="15 Jajanan dengan Gula Tertinggi",
            labels={'gula_g': 'Gula (gram)', 'nama_makanan': 'Jajanan'},
            color='gula_g',
            color_continuous_scale='Reds'
        )
        # Tambahkan garis vertikal sebagai penanda ambang batas
        fig_sugar.add_vline(x=ambang_gula, line_width=3, line_dash="dash", line_color="black", 
                            annotation_text=f"Batas {ambang_gula}g", annotation_position="top right")
        fig_sugar.update_layout(yaxis={'categoryorder':'total ascending'})
        st.plotly_chart(fig_sugar, use_container_width=True)
        
    with col2:
        over_limit = df[df['gula_g'] > ambang_gula].sort_values(by='gula_g', ascending=False)
        st.metric(label=f"Jajanan Melebihi {ambang_gula}g Gula", value=f"{len(over_limit)} Menu")
        st.markdown(f"**Daftar Teratas (> {ambang_gula}g):**")
        over_limit_display = over_limit[['nama_makanan', 'gula_g']].reset_index(drop=True)
        over_limit_display.index += 1
        st.dataframe(over_limit_display,height=280)

    st.markdown("---")

    # PERTANYAAN BISNIS 2: Hubungan Kalori dan Gula
    st.header("2. Analisis Sumber Kalori (Gula vs Lemak)")
    st.markdown("**Pertanyaan Bisnis:** Apakah jajanan dengan kalori tinggi selalu memiliki kadar gula yang tinggi, atau apakah kalori tersebut lebih banyak berasal dari lemak?")
    
    fig_scatter = px.scatter(
        filtered_df,
        x='gula_g',
        y='kalori_kkal',
        size='lemak_g',
        color='lemak_g',
        hover_name='nama_makanan',
        title="Hubungan Kalori vs Gula (Ukuran & Warna merepresentasikan Lemak)",
        labels={
            'gula_g': 'Kandungan Gula (gram)',
            'kalori_kkal': 'Total Kalori (kkal)',
            'lemak_g': 'Kandungan Lemak (gram)'
        },
        color_continuous_scale='Plasma'
    )
    st.plotly_chart(fig_scatter, use_container_width=True)
    st.caption("💡 *Insight:* Jika sebuah jajanan berada di area kiri atas (kalori tinggi, gula rendah) dengan lingkaran besar, artinya kalori makanan tersebut lebih didominasi oleh lemak (contoh: gorengan/kue berbahan santan kental).")

    st.markdown("---")

    # PERTANYAAN BISNIS 3: Kategorisasi Risiko
    st.header("3. Distribusi Kategorisasi Risiko Gula")
    st.markdown("**Pertanyaan Bisnis:** Bagaimana distribusi jajanan pasar jika dikelompokkan berdasarkan tingkat risiko gula?")
    
    col_pie, col_desc = st.columns([1, 1])
    
    with col_pie:
        risiko_counts = df['Kategori Risiko Gula'].value_counts().reset_index() 
        risiko_counts.columns = ['Kategori Risiko', 'Jumlah']
        risiko_counts.index = risiko_counts.index + 1
        
        fig_pie = px.pie(
            risiko_counts, 
            values='Jumlah', 
            names='Kategori Risiko',
            color='Kategori Risiko',
            color_discrete_map={'Rendah': 'green', 'Sedang': 'orange', 'Tinggi': 'red'},
            hole=0.4
        )
        st.plotly_chart(fig_pie, use_container_width=True)
        
    with col_desc:
        st.markdown("#### **Detail Pembagian Risiko (Berdasarkan porsi):**")
        st.markdown("- **🟢 Risiko Rendah (≤ 10g Gula):** Cocok untuk konsumsi harian ringan.")
        st.markdown("- **🟡 Risiko Sedang (10.1g - 20g Gula):** Perlu dibatasi agar tidak berlebihan.")
        st.markdown("- **🔴 Risiko Tinggi (> 20g Gula):** Sangat manis, mendekati atau melewati batas harian ideal.")
        
        # Tampilkan ringkasan jumlah
        st.dataframe(risiko_counts, use_container_width=True)
        

    st.markdown("---")

    # PERTANYAAN BISNIS 4: Estimasi Glycemic Load (Diabetes Alert)
    st.header("4. Alert Diabetes: Estimasi Glycemic Load (GL) Tertinggi")
    st.markdown("**Pertanyaan Bisnis:** Jajanan mana yang perlu paling diwaspadai oleh penderita diabetes berdasarkan nilai estimasi Glycemic Load-nya?")
    
    # Filter Glycemic Load Tinggi (GL > 20 dianggap Tinggi)
    high_gl = df.nlargest(10, 'estimasi_glycemic_load')
    
    fig_gl = px.bar(
        high_gl,
        x='estimasi_glycemic_load',
        y='nama_makanan',
        orientation='h',
        title="Top 10 Jajanan dengan Beban Glikemik (Glycemic Load) Tertinggi",
        labels={'estimasi_glycemic_load': 'Glycemic Load (GL)', 'nama_makanan': 'Nama Jajanan'},
        color='estimasi_glycemic_load',
        color_continuous_scale='YlOrRd'
    )
    fig_gl.update_layout(yaxis={'categoryorder':'total ascending'})
    st.plotly_chart(fig_gl, use_container_width=True)
    
    st.warning("⚠️ **Catatan Edukasi Diabetes:** Jajanan dengan nilai Glycemic Load (GL) > 20 (warna merah tua) dapat menyebabkan lonjakan gula darah secara cepat dan drastis. Penderita diabetes disarankan untuk menghindari atau sangat membatasi makanan di atas.")

    # TABEL DATA UTAMA (Eksplorasi Lanjutan)
    st.markdown("---")
    st.header("Eksplorasi Data Master")
    display_df = filtered_df.reset_index(drop=True)
    display_df.index += 1  
    
    # Tampilkan dengan tinggi (height) sesuai Solusi 1
    st.dataframe(display_df, use_container_width=True, height=600)

except FileNotFoundError:
    st.error("File `dataset_nutrisi_lengkap_filled.csv` tidak ditemukan. Pastikan file berada di folder yang sama dengan skrip ini.")