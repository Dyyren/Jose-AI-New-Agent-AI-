import streamlit as st
import streamlit.components.v1 as components
from groq import Groq
import base64
import pypdf
import requests
from bs4 import BeautifulSoup
from tavily import TavilyClient

st.set_page_config(page_title="Jose AI Pro", page_icon="🤖")

# --- CSS TEMA HITAM - ABU - ORANYE (TATA LETAK TETAP) ---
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
    h1, h2, h3 {
        color: #ff7b00 !important;
    }
    div.stButton > button {
        background-color: #222225 !important;
        color: #f5f5f5 !important;
        border: 1px solid #38383d !important;
    }
    div.stButton > button:hover {
        border-color: #ff6b00 !important;
        color: #ff8533 !important;
    }
    div[data-testid="stChatInput"] {
        background-color: #1a1a1d !important;
        border: 1px solid #36363b !important;
    }
    div[data-testid="stChatInput"]:focus-within {
        border-color: #ff6b00 !important;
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
</style>
""", unsafe_allow_html=True)

st.title("🤖 Jose AI Assistant Pro")

# Ambil API Keys dari Secrets
groq_key = st.secrets.get("GROQ_API_KEY", "")
tavily_key = st.secrets.get("TAVILY_API_KEY", "")

if not groq_key:
    st.error("GROQ_API_KEY belum dipasang di Secrets!")
    st.stop()

client = Groq(api_key=groq_key)

# Key dinamis untuk me-reset draft lampiran setelah dikirim
if "upload_key" not in st.session_state:
    st.session_state.upload_key = 0

k = st.session_state.upload_key

# --- MENU SAMPING (SIDEBAR) UNTUK UPLOAD & FITUR ---
with st.sidebar:
    st.header("📎 Lampiran & Alat")
    
    pakai_internet = st.toggle("🌐 Cari di Internet (Info Terbaru)", value=True)
    dokumen = st.file_uploader("📄 Upload Dokumen (PDF/TXT)", type=["pdf", "txt"], key=f"dok_{k}")
    gambar = st.file_uploader("🖼️ Upload Foto (JPG/PNG)", type=["jpg", "jpeg", "png"], key=f"gbr_{k}")
    link_url = st.text_input("🔗 Tempel Link Website (opsional)", key=f"lnk_{k}")

    if st.button("🗑️ Hapus Riwayat Chat"):
        st.session_state.messages = []
        st.session_state.upload_key += 1
        st.rerun()

# Fungsi pembantu membaca teks dari PDF/TXT
def baca_dokumen(file):
    if file.name.endswith(".pdf"):
        reader = pypdf.PdfReader(file)
        return "\n".join([page.extract_text() or "" for page in reader.pages])[:3500]
    return file.read().decode("utf-8", errors="ignore")[:3500]

# Fungsi pembantu mengambil teks & metadata dari Link Website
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

# Fungsi mengecek apakah pesan cuma sapaan/obrolan ringan (tidak perlu browsing)
def perlu_browsing(teks, ada_link):
    if ada_link:
        return True
    kata_kunci_santai = {"halo", "hai", "hi", "hello", "p", "ping", "tes", "test", "pagi", "siang", "sore", "malam", "makasih", "thanks", "oke", "ok", "sip", "mantap"}
    bersih = teks.lower().strip(" ?!.,")
    if bersih in kata_kunci_santai or len(bersih.split()) <= 2:
        return False
    return True

# Inisialisasi riwayat chat
if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# Kotak Input Chat
if prompt := st.chat_input("Tanya apa saja, atau bahas file/foto/link di samping..."):
    label_lampiran = []
    if dokumen:
        label_lampiran.append(f"📄 `{dokumen.name}`")
    if gambar:
        label_lampiran.append(f"🖼️ `{gambar.name}`")
    if link_url:
        label_lampiran.append(f"🔗 {link_url}")
    
    tampilan_user = prompt
    if label_lampiran:
        tampilan_user = f"{prompt}\n\n*Lampiran: {' | '.join(label_lampiran)}*"

    st.session_state.messages.append({"role": "user", "content": tampilan_user})
    with st.chat_message("user"):
        st.markdown(tampilan_user)
        if gambar:
            st.image(gambar, width=250)

    with st.chat_message("assistant"):
        with st.spinner("Sedang berpikir..."):
            konteks_tambahan = ""

            if dokumen:
                isi_dok = baca_dokumen(dokumen)
                konteks_tambahan += f"\n\n[ISI DOKUMEN '{dokumen.name}']:\n{isi_dok}"

            if link_url:
                isi_web = baca_link(link_url)
                konteks_tambahan += f"\n\n[ISI LINK {link_url}]:\n{isi_web}"

            # Hanya cari ke internet jika memang pertanyaan informasi (bukan sapaan pendek)
            if pakai_internet and tavily_key and not gambar and not dokumen and perlu_browsing(prompt, bool(link_url)):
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
                        model="qwen/qwen3.8-27b",
                        messages=pesan_vision
                    )
                else:
                    pesan_kirim = [
                        {
                            "role": "system",
                            "content": (
                                "Kamu adalah Jose AI, asisten pribadi yang santai, ramah, dan natural seperti teman ngobrol. "
                                "Jawablah sesuai konteks: kalau pengguna hanya menyapa atau ngobrol ringan, balas singkat dan santai saja (jangan memberi penjelasan ensiklopedia). "
                                "Gunakan data dokumen, link, atau hasil internet hanya jika benar-benar relevan dengan pertanyaan pengguna, dan jangan pernah menyebut kalimat 'dari hasil pencarian yang dilampirkan'."
                            )
                        }
                    ]
                    for m in st.session_state.messages[-5:-1]:
                        pesan_kirim.append({"role": m["role"], "content": m["content"][:2000]})
                    
                    pesan_kirim.append({"role": "user", "content": f"{prompt}{konteks_tambahan}"})

                    balasan = client.chat.completions.create(
                        model="openai/gpt-oss-120b",
                        messages=pesan_kirim
                    )

                jawaban = balasan.choices[0].message.content
            except Exception as e:
                jawaban = f"⚠️ Maaf, permintaan terlalu panjang atau kuota sementara penuh. Coba klik **Hapus Riwayat Chat** di samping lalu ulangi.\n\n*(Detail: `{str(e)[:150]}`)*"

            st.markdown(jawaban)

    st.session_state.messages.append({"role": "assistant", "content": jawaban})

    if dokumen or gambar or link_url:
        st.session_state.upload_key += 1
        st.rerun()

# --- AUTO SCROLL KE PESAN TERBARU ---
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
