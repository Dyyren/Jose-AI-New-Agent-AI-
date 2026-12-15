import streamlit as st
import streamlit.components.v1 as components
from groq import Groq
import base64
import pypdf
import requests
from bs4 import BeautifulSoup
from tavily import TavilyClient

st.set_page_config(
    page_title="Jose AI",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- CSS KUSTOM TEMA HITAM - ABU - ORANYE ---
st.markdown("""
<style>
    .stApp {
        background-color: #0f0f10;
        color: #f0f0f0;
    }
    section[data-testid="stSidebar"] {
        background-color: #18181a;
        border-right: 1px solid #2b2b2e;
    }
    header[data-testid="stHeader"] {
        background-color: transparent;
    }
    footer {visibility: hidden;}

    .hero-container {
        text-align: center;
        margin-top: 14vh;
        margin-bottom: 3vh;
    }
    .hero-title {
        font-size: 2.6rem;
        font-weight: 700;
        background: linear-gradient(90deg, #ff6b00, #ff9e2c, #ff5500);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.3rem;
    }
    .hero-subtitle {
        font-size: 1.45rem;
        color: #a0a0a5;
        font-weight: 400;
    }

    div.stButton > button, div[data-testid="stPopover"] > button {
        background-color: #222225 !important;
        color: #f5f5f5 !important;
        border: 1px solid #38383d !important;
        border-radius: 14px !important;
        transition: all 0.2s ease;
    }
    div.stButton > button:hover, div[data-testid="stPopover"] > button:hover {
        border-color: #ff6b00 !important;
        color: #ff8533 !important;
        background-color: #292421 !important;
    }

    div[data-testid="stChatInput"] {
        background-color: #1a1a1d !important;
        border: 1px solid #36363b !important;
        border-radius: 28px !important;
        padding: 4px 10px !important;
    }
    div[data-testid="stChatInput"]:focus-within {
        border-color: #ff6b00 !important;
        box-shadow: 0 0 8px rgba(255, 107, 0, 0.25);
    }
    div[data-testid="stChatInput"] textarea {
        color: #f2f2f2 !important;
    }
    div[data-testid="stChatInput"] button {
        color: #ff6b00 !important;
    }

    div[data-baseweb="checkbox"] input:checked + div {
        background-color: #ff6b00 !important;
    }
    a {
        color: #ff8533 !important;
    }

    div[data-testid="stChatMessage"] {
        background-color: transparent;
        max-width: 820px;
        margin: 0 auto;
    }
</style>
""", unsafe_allow_html=True)

groq_key = st.secrets.get("GROQ_API_KEY", "")
tavily_key = st.secrets.get("TAVILY_API_KEY", "")

if not groq_key:
    st.error("GROQ_API_KEY belum dipasang di Secrets!")
    st.stop()

client = Groq(api_key=groq_key)

if "messages" not in st.session_state:
    st.session_state.messages = []

# --- SIDEBAR HITAM ABU ORANYE ---
with st.sidebar:
    st.markdown("### <span style='color:#ff6b00;'>✦</span> Jose AI", unsafe_allow_html=True)
    
    if st.button("📝  Percakapan baru", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

    st.markdown("---")
    st.caption("Pengaturan Asisten")
    pakai_internet = st.toggle("🌐 Telusuri Web (Info Terbaru)", value=True)
    mode_model = st.selectbox(
        "Mode Kecerdasan",
        ["Otomatis (GPT-OSS 120B)", "Cepat (GPT-OSS 20B)"],
        index=0
    )

    st.markdown("<div style='height: 35vh;'></div>", unsafe_allow_html=True)
    st.markdown("---")
    st.caption("👤 Darrent Christopher Jose")

# Fungsi Pembantu Dokumen & Link (Dibatasi 3500 karakter agar aman dari batas token Groq)
def baca_dokumen(file):
    if file.name.endswith(".pdf"):
        reader = pypdf.PdfReader(file)
        return "\n".join([page.extract_text() or "" for page in reader.pages])[:3500]
    return file.read().decode("utf-8", errors="ignore")[:3500]

def baca_link(url):
    try:
        res = requests.get(url, timeout=8, headers={"User-Agent": "Mozilla/5.0"})
        soup = BeautifulSoup(res.text, "html.parser")
        for s in soup(["script", "style", "nav", "footer"]):
            s.decompose()
        judul = soup.title.string.strip() if soup.title and soup.title.string else ""
        meta_desc = ""
        tag_meta = soup.find("meta", attrs={"name": "description"})
        if tag_meta and tag_meta.get("content"):
            meta_desc = tag_meta["content"].strip()
        isi_teks = " ".join(soup.stripped_strings)[:3000]
        return f"Judul: {judul}\nDeskripsi: {meta_desc}\nCuplikan Isi: {isi_teks}"
    except Exception as e:
        return f"Gagal membaca link secara langsung: {e}"

# --- TAMPILAN AWAL ---
if len(st.session_state.messages) == 0:
    st.markdown("""
        <div class="hero-container">
            <div class="hero-title">Halo, Jose</div>
            <div class="hero-subtitle">Sebaiknya kita mulai dari mana?</div>
        </div>
    """, unsafe_allow_html=True)

# --- TAMPILKAN RIWAYAT OBROLAN ---
for msg in st.session_state.messages:
    avatar_icon = "👤" if msg["role"] == "user" else "🔥"
    with st.chat_message(msg["role"], avatar=avatar_icon):
        st.markdown(msg["content"])

# --- MENU LAMPIRAN (+) DI DEKAT KOTAK CHAT ---
col_kosong1, col_tengah, col_kosong2 = st.columns([1, 3, 1])
with col_tengah:
    with st.popover("➕  Upload file, foto, atau link"):
        dokumen = st.file_uploader("📄 Upload file (PDF / TXT)", type=["pdf", "txt"])
        gambar = st.file_uploader("🖼️ Upload gambar (JPG / PNG)", type=["jpg", "jpeg", "png"])
        link_url = st.text_input("🔗 Tempel link website")

# --- KOTAK INPUT CHAT ---
prompt = st.chat_input("Minta Jose AI...")

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user", avatar="👤"):
        st.markdown(prompt)
        if gambar:
            st.image(gambar, width=260)

    with st.chat_message("assistant", avatar="🔥"):
        with st.spinner("Sedang berpikir..."):
            konteks_tambahan = ""

            if dokumen:
                konteks_tambahan += f"\n\n[ISI DOKUMEN '{dokumen.name}']:\n{baca_dokumen(dokumen)}"

            if link_url:
                konteks_tambahan += f"\n\n[INFO LINK {link_url}]:\n{baca_link(link_url)}"

            # Jika ada link dimasukkan, ikut cari info link tsb via Tavily agar akurat (terutama untuk YouTube/Sosmed)
            if pakai_internet and tavily_key and not gambar:
                try:
                    tavily = TavilyClient(api_key=tavily_key)
                    query_cari = f"{prompt} {link_url}".strip()
                    hasil_cari = tavily.search(query=query_cari, max_results=3)
                    info_web = "\n".join([f"- {r['title']}: {r['content'][:400]} ({r['url']})" for r in hasil_cari["results"]])
                    konteks_tambahan += f"\n\n[HASIL PENCARIAN INTERNET]:\n{info_web}"
                except Exception:
                    pass

            try:
                if gambar:
                    img_bytes = gambar.getvalue()
                    b64_img = base64.b64encode(img_bytes).decode("utf-8")
                    mime_type = gambar.type

                    pesan_vision = [
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": f"{prompt}\n{konteks_tambahan}"},
                                {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{b64_img}"}}
                            ]
                        }
                    ]
                    balasan = client.chat.completions.create(
                        model="meta-llama/llama-4-scout-17b-16e-instruct",
                        messages=pesan_vision
                    )
                else:
                    model_dipilih = "openai/gpt-oss-120b" if "120B" in mode_model else "openai/gpt-oss-20b"
                    pesan_kirim = [
                        {"role": "system", "content": "Kamu adalah Jose AI, asisten cerdas berbahasa Indonesia dengan gaya ramah, rapi, dan terstruktur. Gunakan konteks dokumen, link, atau hasil pencarian internet yang diberikan agar jawaban akurat."}
                    ]
                    # Hanya ambil 4 pesan terakhir agar kuota token Groq tidak kepenuhan
                    for m in st.session_state.messages[-5:-1]:
                        pesan_kirim.append({"role": m["role"], "content": m["content"][:2000]})
                    
                    pesan_kirim.append({"role": "user", "content": f"{prompt}{konteks_tambahan}"})

                    balasan = client.chat.completions.create(
                        model=model_dipilih,
                        messages=pesan_kirim
                    )

                jawaban = balasan.choices[0].message.content
            except Exception as e:
                jawaban = f"⚠️ Maaf, permintaan terlalu panjang atau kuota sementara penuh. Coba klik **Percakapan baru** di samping lalu ulangi lagi.\n\n*(Detail teknis: `{str(e)[:150]}`)*"

            st.markdown(jawaban)

    st.session_state.messages.append({"role": "assistant", "content": jawaban})

# --- AUTO SCROLL KE BAWAH ---
if st.session_state.messages:
    components.html(
        """
        <script>
            var main = window.parent.document.querySelector('section.main');
            if (main) {
                main.scrollTo({ top: main.scrollHeight, behavior: 'smooth' });
            }
        </script>
        """,
        height=0,
    )
