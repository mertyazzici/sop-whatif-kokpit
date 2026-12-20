import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from google import genai

# ==============================================================================
# SAYFA AYARLARI
# ==============================================================================
st.set_page_config(
    page_title="AI Destekli S&OP What-If Kokpiti",
    page_icon="🏭",
    layout="wide"
)

# ==============================================================================
# VERİ YÜKLEME (ÖNBELLEKLİ - HIZLI AÇILIŞ İÇİN)
# ==============================================================================
@st.cache_data
def veriyi_yukle():
    return pd.read_csv("baz_tahmin_3ay.csv")

df_baz = veriyi_yukle()

burolar_list  = ["Tümü"] + sorted(df_baz["Bürolar"].unique().tolist())
lokasyon_list = ["Tümü"] + sorted(df_baz["Lokasyon"].unique().tolist())
kategori_list = ["Tümü"] + sorted(df_baz["Kategori"].unique().tolist())
ufuk_list     = ["Tümü (3 Aylık Toplam)", "M+1 (2026-12)", "M+2 (2027-01)", "M+3 (2027-02)"]

FIYAT_MALIYET = {
    "KATEGORİ H.Y": {"fiyat": 4200, "maliyet": 3250},
    "KATEGORİ K.Y": {"fiyat": 5100, "maliyet": 3850},
    "KATEGORİ B.Y": {"fiyat": 5600, "maliyet": 4200},
    "KATEGORİ H.M": {"fiyat": 5800, "maliyet": 4450},
    "KATEGORİ K.M": {"fiyat": 6900, "maliyet": 5150},
    "KATEGORİ B.M": {"fiyat": 7400, "maliyet": 5500},
    "KATEGORİ L":   {"fiyat": 8200, "maliyet": 6050},
}

def fmt_tr(sayi):
    return f"{sayi:,.0f}".replace(",", ".")

# ==============================================================================
# SESSION STATE (TEK TIKLA DEMO BUTONLARI İÇİN)
# ==============================================================================
varsayilanlar = {
    "ufuk": "Tümü (3 Aylık Toplam)",
    "buro": "Tümü",
    "lokasyon": "Tümü",
    "kategori": "Tümü",
    "fiyat": 0,
    "iskonto": 0,
    "vade": 60,
    "termin": 5,
    "maliyet": 0,
    "bakim": 0,
    "rakip": 0,
    "euro": 38.0,
    "faiz": 3.0,
}

for k, v in varsayilanlar.items():
    if k not in st.session_state:
        st.session_state[k] = v

def senaryo_1_yukle():
    st.session_state.update({
        "ufuk": "Tümü (3 Aylık Toplam)", "buro": "Tümü", "lokasyon": "Tümü", "kategori": "Tümü",
        "fiyat": 4, "iskonto": 0, "vade": 45, "termin": 5, "maliyet": 12, "bakim": 0,
        "rakip": 0, "euro": 38.0, "faiz": 3.0
    })

def senaryo_2_yukle():
    st.session_state.update({
        "ufuk": "Tümü (3 Aylık Toplam)", "buro": "Büro İh", "lokasyon": "Tümü", "kategori": "Tümü",
        "fiyat": 0, "iskonto": 0, "vade": 60, "termin": 10, "maliyet": 4, "bakim": 18,
        "rakip": 0, "euro": 44.0, "faiz": 3.0
    })

def baz_senaryo_sifirla():
    st.session_state.update(varsayilanlar)

# ==============================================================================
# BAŞLIK VE TEK TIKLA DEMO BUTONLARI
# ==============================================================================
st.title("🏭 AI Destekli S&OP 'What-If' Senaryo Kokpiti")
st.caption("3 yıllık veriden eğitilen **XGBoost (M+1, M+2, M+3)** baz tahmini üzerinde ticari, operasyonel ve makroekonomik şokları anlık simüle edin.")

b1, b2, b3 = st.columns(3)
b1.button("🔥 Senaryo 1: Hammadde Şoku (+%12 Maliyet)", on_click=senaryo_1_yukle, use_container_width=True, type="primary")
b2.button("🚢 Senaryo 2: İhracat & Bakım Duruşu (%18 Kayıp)", on_click=senaryo_2_yukle, use_container_width=True)
b3.button("🔄 Baz Senaryoya Sıfırla", on_click=baz_senaryo_sifirla, use_container_width=True)

st.divider()

# ==============================================================================
# ÜST FİLTRELER
# ==============================================================================
f1, f2, f3, f4 = st.columns(4)
ufuk_secim     = f1.selectbox("📅 Planlama Ufku", ufuk_list, key="ufuk")
buro_secim     = f2.selectbox("🏢 Bürolar", burolar_list, key="buro")
lokasyon_secim = f3.selectbox("📍 Lokasyon", lokasyon_list, key="lokasyon")
kategori_secim = f4.selectbox("📦 Kategori", kategori_list, key="kategori")

# ==============================================================================
# 9 WHAT-IF KONTROL ÇUBUĞU (3 GRUP)
# ==============================================================================
with st.expander("🎛️ What-If Simülasyon Parametreleri (9 Kontrol Çubuğu)", expanded=True):
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("**A. Ticari & Satış Stratejisi**")
        fiyat_degisim = st.slider("Birim Fiyat Değişimi (%)", -15, 25, step=1, key="fiyat")
        iskonto       = st.slider("İskonto Oranı (%)", 0, 15, step=1, key="iskonto")
        vade_gun      = st.slider("Bayi Vade Süresi (Gün)", 30, 120, step=15, key="vade")
    with c2:
        st.markdown("**B. Üretim & Tedarik Zinciri**")
        termin_gun   = st.slider("Teslimat / Termin Süresi (Gün)", 3, 21, step=1, key="termin")
        maliyet_soku = st.slider("Hammadde & Enerji Maliyet Şoku (%)", -10, 30, step=1, key="maliyet")
        bakim_durusu = st.slider("Bakım Duruşu Kapasite Kaybı (%)", 0, 35, step=1, key="bakim")
    with c3:
        st.markdown("**C. Makroekonomi & Rekabet**")
        rakip_fiyat = st.slider("Rakip Fiyat Hamlesi (%)", -15, 15, step=1, key="rakip")
        euro_kuru   = st.slider("Euro Kuru (TL)", 32.0, 50.0, step=0.5, key="euro")
        konut_faizi = st.slider("Konut Kredisi Faizi (Aylık %)", 1.5, 5.5, step=0.25, key="faiz")

# ==============================================================================
# HESAPLAMA MOTORU
# ==============================================================================
df = df_baz.copy()
if ufuk_secim != "Tümü (3 Aylık Toplam)":
    df = df[df["Ufuk"] == ufuk_secim.split(" ")[0]]
if buro_secim != "Tümü":
    df = df[df["Bürolar"] == buro_secim]
if lokasyon_secim != "Tümü":
    df = df[df["Lokasyon"] == lokasyon_secim]
if kategori_secim != "Tümü":
    df = df[df["Kategori"] == kategori_secim]

if df.empty:
    st.warning("Seçili filtrelere ait veri bulunamadı.")
    st.stop()

# Baz finansal değerler
df["Baz_Fiyat"]   = df["Kategori"].map(lambda x: FIYAT_MALIYET.get(x, {"fiyat": 5500})["fiyat"])
df["Baz_Maliyet"] = df["Kategori"].map(lambda x: FIYAT_MALIYET.get(x, {"maliyet": 4100})["maliyet"])
baz_fin_orani     = (60 / 30.0) * 0.035

df["Baz_Satis"]   = np.minimum(df["Baz_Talep_Tahmini"], df["Baz_Kapasite"])
df["Baz_Ciro"]    = df["Baz_Satis"] * df["Baz_Fiyat"]
df["Baz_Top_Mal"] = df["Baz_Satis"] * df["Baz_Maliyet"] + (df["Baz_Ciro"] * baz_fin_orani)
df["Baz_Net_Kar"] = df["Baz_Ciro"] - df["Baz_Top_Mal"]

# Esneklik çarpanları
net_fiyat_etkisi = (fiyat_degisim - iskonto) / 100.0
fiyat_carpani    = 1.0 - (1.25 * net_fiyat_etkisi)

vade_farki      = (vade_gun - 60) / 30.0
vade_duyarlilik = np.where(df["Bürolar"] == "Büro İh", 0.02, 0.06)
vade_carpani    = 1.0 + (vade_farki * vade_duyarlilik)

termin_kaybi   = max(0, termin_gun - 7) * np.where(df["Bürolar"] == "Büro İm", 0.025, 0.015)
termin_carpani = np.maximum(0.5, 1.0 - termin_kaybi)

rakip_carpani = 1.0 + (0.60 * (rakip_fiyat / 100.0))

kur_degisim = (euro_kuru - 38.0) / 38.0
kur_carpani = np.where(df["Bürolar"] == "Büro İh", 1.0 + (0.90 * kur_degisim), 1.0 - (0.10 * kur_degisim))

faiz_farki   = konut_faizi - 3.0
faiz_carpani = np.where(df["Bürolar"] == "Büro İh", 1.0, 1.0 - (0.04 * faiz_farki))

df["Senaryo_Talep"] = (
    df["Baz_Talep_Tahmini"] * fiyat_carpani * vade_carpani *
    termin_carpani * rakip_carpani * kur_carpani * faiz_carpani
).clip(lower=0).round(0)

# Kapasite ve kayıp satış
df["Etkin_Kapasite"]    = (df["Baz_Kapasite"] * (1.0 - bakim_durusu / 100.0)).clip(lower=0).round(0)
df["Gerceklesen_Satis"] = np.minimum(df["Senaryo_Talep"], df["Etkin_Kapasite"])
df["Kayip_Satis_Adet"]  = (df["Senaryo_Talep"] - df["Gerceklesen_Satis"]).clip(lower=0)

# Senaryo finansalları
kur_maliyet_etkisi = max(0, kur_degisim) * 0.30
df["Senaryo_Fiyat"]   = df["Baz_Fiyat"] * (1.0 + fiyat_degisim / 100.0) * (1.0 - iskonto / 100.0)
df["Senaryo_Maliyet"] = df["Baz_Maliyet"] * (1.0 + maliyet_soku / 100.0 + kur_maliyet_etkisi)

senaryo_fin_orani     = (vade_gun / 30.0) * 0.035
df["Senaryo_Ciro"]    = df["Gerceklesen_Satis"] * df["Senaryo_Fiyat"]
df["Senaryo_Fin_Mal"] = df["Senaryo_Ciro"] * senaryo_fin_orani
df["Senaryo_Top_Mal"] = (df["Gerceklesen_Satis"] * df["Senaryo_Maliyet"]) + df["Senaryo_Fin_Mal"]
df["Senaryo_Net_Kar"] = df["Senaryo_Ciro"] - df["Senaryo_Top_Mal"]
df["Kayip_Ciro_TL"]   = df["Kayip_Satis_Adet"] * df["Senaryo_Fiyat"]

# Toplam KPI'lar
baz_talep_top    = df["Baz_Talep_Tahmini"].sum()
sen_satis_top    = df["Gerceklesen_Satis"].sum()
etkin_kap_top    = df["Etkin_Kapasite"].sum()
kayip_adet_top   = df["Kayip_Satis_Adet"].sum()
kayip_ciro_top   = df["Kayip_Ciro_TL"].sum()
baz_ciro_top     = df["Baz_Ciro"].sum()
sen_ciro_top     = df["Senaryo_Ciro"].sum()
baz_kar_top      = df["Baz_Net_Kar"].sum()
sen_kar_top      = df["Senaryo_Net_Kar"].sum()
kar_fark         = sen_kar_top - baz_kar_top
kar_fark_yuzde   = (kar_fark / abs(baz_kar_top) * 100) if baz_kar_top != 0 else 0
kapasite_doluluk = (df["Senaryo_Talep"].sum() / etkin_kap_top * 100) if etkin_kap_top > 0 else 0

# ==============================================================================
# ALARM VE KPI KARTLARI
# ==============================================================================
if kayip_adet_top > 0:
    st.error(f"🔴 **DARBOĞAZ ALARMI:** {fmt_tr(kayip_adet_top)} birim kayıp satış ({fmt_tr(kayip_ciro_top)} ₺ kayıp ciro) oluşuyor!")
elif kapasite_doluluk > 92:
    st.warning(f"🟡 **Kritik Kapasite Sınırı:** Doluluk oranı %{kapasite_doluluk:.1f} seviyesinde.")
else:
    st.success(f"🟢 **Kapasite Dengeli:** Doluluk oranı %{kapasite_doluluk:.1f} — Tüm talep karşılanabiliyor.")

k1, k2, k3, k4 = st.columns(4)
k1.metric("Satış Hacmi (Birim)", fmt_tr(sen_satis_top), f"{fmt_tr(sen_satis_top - baz_talep_top)} birim")
k2.metric("Toplam Ciro (TL)", f"{fmt_tr(sen_ciro_top)} ₺", f"{fmt_tr(sen_ciro_top - baz_ciro_top)} ₺")
k3.metric("Net Kâr (TL)", f"{fmt_tr(sen_kar_top)} ₺", f"%{kar_fark_yuzde:+.1f} ({fmt_tr(kar_fark)} ₺)")
k4.metric("Kapasite Doluluğu", f"%{kapasite_doluluk:.1f}", f"Kayıp: {fmt_tr(kayip_adet_top)} birim", delta_color="inverse")

# ==============================================================================
# 2'Lİ GÖRSEL ANALİZ PANELİ
# ==============================================================================
fig, axes = plt.subplots(1, 2, figsize=(13, 4.5))

aylik = df.groupby("Ufuk")[["Baz_Talep_Tahmini", "Senaryo_Talep", "Etkin_Kapasite"]].sum().reset_index()
x = np.arange(len(aylik))
w = 0.26
axes[0].bar(x - w, aylik["Baz_Talep_Tahmini"], width=w, label="Baz Talep (XGB)", color="#4e79a7")
axes[0].bar(x,     aylik["Senaryo_Talep"],     width=w, label="Senaryo Talebi",  color="#f28e2b")
axes[0].bar(x + w, aylik["Etkin_Kapasite"],    width=w, label="Etkin Kapasite",  color="#59a14f")
axes[0].set_xticks(x)
axes[0].set_xticklabels(aylik["Ufuk"], fontweight="bold")
axes[0].set_title("Aylık Talep ve Kapasite Dengesi", fontweight="bold")
axes[0].set_ylabel("Miktar")
axes[0].legend()
axes[0].grid(axis="y", alpha=0.3)

kategoriler_fin = ["Toplam Ciro", "Top. Maliyet+Fin.", "Net Kâr"]
baz_vals = [baz_ciro_top / 1e6, df["Baz_Top_Mal"].sum() / 1e6, baz_kar_top / 1e6]
sen_vals = [sen_ciro_top / 1e6, df["Senaryo_Top_Mal"].sum() / 1e6, sen_kar_top / 1e6]
xf = np.arange(len(kategoriler_fin))
axes[1].bar(xf - 0.18, baz_vals, width=0.35, label="Baz Senaryo", color="#76b7b2")
axes[1].bar(xf + 0.18, sen_vals, width=0.35, label="What-If Senaryo", color="#e15759")
axes[1].set_xticks(xf)
axes[1].set_xticklabels(kategoriler_fin, fontweight="bold")
axes[1].set_title("Finansal Etki Analizi (Milyon TL)", fontweight="bold")
axes[1].set_ylabel("Milyon TL")
axes[1].legend()
axes[1].grid(axis="y", alpha=0.3)

plt.tight_layout()
st.pyplot(fig)
plt.close(fig)

# ==============================================================================
# KARAR DESTEK ÖZETİ & GEMINI AI
# ==============================================================================
darbogaz_df = df[df["Kayip_Satis_Adet"] > 0].sort_values(by="Kayip_Ciro_TL", ascending=False).head(8)
darbogaz_ozet = "Darboğaz yok." if darbogaz_df.empty else (
    f"En büyük darboğaz {darbogaz_df.iloc[0]['Lokasyon']} - {darbogaz_df.iloc[0]['Kategori']} ({darbogaz_df.iloc[0]['Ufuk']}) segmentinde "
    f"{fmt_tr(darbogaz_df.iloc[0]['Kayip_Satis_Adet'])} birim kayıp satış ile oluşuyor."
)

st.subheader("🧠 S&OP Karar Destek Özeti")
st.markdown(f"- **Kârlılık Etkisi:** Net Kâr baz plana göre **%{kar_fark_yuzde:+.1f}** değişmektedir.")
if kayip_adet_top > 0:
    st.markdown(f"- **Darboğaz Uyarısı:** {darbogaz_ozet} Yüksek marjlı kategorilere (`KATEGORİ L`, `KATEGORİ B.M`, `KATEGORİ K.M`) öncelik verilmesi önerilir.")
else:
    st.markdown("- **Kapasite Durumu:** Mevcut etkin kapasite talebi karşılamaktadır.")
if maliyet_soku > 5:
    st.markdown("- **Maliyet Önerisi:** Yüksek zam yerine vade süresini 60 gün altına çekerek finansman maliyetini düşürmeyi test edebilirsiniz.")
elif vade_gun > 75:
    st.markdown("- **Finansman Uyarısı:** Vadenin uzaması satış hacmini desteklese de finansman yükü Net Kârı baskılamaktadır.")

# Gemini API (Secrets üzerinden veya opsiyonel kutudan)
secret_key = st.secrets.get("GEMINI_API_KEY", "") if hasattr(st, "secrets") else ""
if st.button("🤖 Gemini AI ile Detaylı Yönetici Özeti Üret"):
    if not secret_key:
        st.info("Streamlit Cloud Secrets bölümüne `GEMINI_API_KEY` eklendiğinde canlı LLM yorumu burada üretilir.")
    else:
        with st.spinner("Gemini S&OP Direktörü senaryoyu yorumluyor..."):
            try:
                client = genai.Client(api_key=secret_key)
                prompt = f"""
Sen ahşap panel sektöründe uzman bir S&OP ve Talep Planlama Direktörüsün.
Aşağıdaki What-If simülasyon sonuçlarını üst yönetim (CEO/CFO) için 4 kısa, net ve aksiyon odaklı Türkçe madde halinde özetle:
- Kapsam: {ufuk_secim} | Büro: {buro_secim} | Lokasyon: {lokasyon_secim} | Kategori: {kategori_secim}
- Şoklar: Fiyat %{fiyat_degisim}, İskonto %{iskonto}, Vade {vade_gun} gün, Termin {termin_gun} gün, Maliyet %{maliyet_soku}, Bakım %{bakim_durusu}, Rakip %{rakip_fiyat}, Euro {euro_kuru} TL, Konut Faizi %{konut_faizi}.
- Sonuç: Baz Net Kâr {fmt_tr(baz_kar_top)} TL -> Senaryo Net Kâr {fmt_tr(sen_kar_top)} TL (Fark: %{kar_fark_yuzde:+.1f}).
- Doluluk: %{kapasite_doluluk:.1f}, Kayıp Satış: {fmt_tr(kayip_adet_top)} birim ({fmt_tr(kayip_ciro_top)} TL).
- Darboğaz: {darbogaz_ozet}
"""
                resp = client.models.generate_content(model="gemini-3.5-flash-lite", contents=prompt)
                st.markdown(resp.text)
            except Exception as e:
                st.error(f"Gemini API hatası: {e}")

# ==============================================================================
# SEGMENT TABLOSU
# ==============================================================================
st.subheader("📋 Segment Bazlı Darboğaz / En Yüksek Kârlı İlk 8 Kalem")
if darbogaz_df.empty:
    tablo_out = df.sort_values(by="Senaryo_Net_Kar", ascending=False).head(8)[
        ["Ufuk", "Bürolar", "Lokasyon", "Kategori", "Senaryo_Talep", "Etkin_Kapasite", "Senaryo_Net_Kar"]
    ].copy()
    tablo_out.columns = ["Ufuk", "Bürolar", "Lokasyon", "Kategori", "Senaryo Talep", "Etkin Kapasite", "Net Kâr (TL)"]
else:
    tablo_out = darbogaz_df[
        ["Ufuk", "Bürolar", "Lokasyon", "Kategori", "Senaryo_Talep", "Etkin_Kapasite", "Kayip_Satis_Adet", "Kayip_Ciro_TL"]
    ].copy()
    tablo_out.columns = ["Ufuk", "Bürolar", "Lokasyon", "Kategori", "Talep", "Kapasite", "Kayıp Satış", "Kayıp Ciro (TL)"]

st.dataframe(tablo_out, use_container_width=True, hide_index=True)
