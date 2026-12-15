import streamlit as st
import streamlit.components.v1 as components
from groq import Groq
import base64
import pypdf
import requests
from bs4 import BeautifulSoup
from tavily import TavilyClient

st.set_page_config(page_title="Jose AI Pro", page_icon="🤖")
st.title("🤖 Jose AI Assistant Pro")

# Ambil API Keys dari Secrets
groq_key = st.secrets.get("GROQ_API_KEY", "")
tavily_key = st.secrets.get("TAVILY_API_KEY", "")

if not groq_key:
    st.error("GROQ_API_KEY belum dipasang di Secrets!")
    st.stop()

client = Groq(api_key=groq_key)

# --- MENU SAMPING (SIDEBAR) UNTUK UPLOAD & FITUR ---
with st.sidebar:
    st.header("📎 Lampiran & Alat")
    
    # 1. Fitur Aktifkan Pencarian Internet
    pakai_internet = st.toggle("🌐 Cari di Internet (Info Terbaru)", value=True)
    
    # 2. Fitur Upload Dokumen (PDF/TXT)
    dokumen = st.file_uploader("📄 Upload Dokumen (PDF/TXT)", type=["pdf", "txt"])
    
    # 3. Fitur Upload Foto
    gambar = st.file_uploader("🖼️ Upload Foto (JPG/PNG)", type=["jpg", "jpeg", "png"])
    
    # 4. Fitur Baca Link URL
    link_url = st.text_input("🔗 Tempel Link Website (opsional)")

    if st.button("🗑️ Hapus Riwayat Chat"):
        st.session_state.messages = []
        st.rerun()

# Fungsi pembantu membaca teks dari PDF/TXT
def baca_dokumen(file):
    if file.name.endswith(".pdf"):
        reader = pypdf.PdfReader(file)
        return "\n".join([page.extract_text() or "" for page in reader.pages])[:12000]
    return file.read().decode("utf-8")[:12000]

# Fungsi pembantu mengambil teks dari Link Website
def baca_link(url):
    try:
        res = requests.get(url, timeout=8, headers={"User-Agent": "Mozilla/5.0"})
        soup = BeautifulSoup(res.text, "html.parser")
        for s in soup(["script", "style"]):
            s.decompose()
        return " ".join(soup.stripped_strings)[:10000]
    except Exception as e:
        return f"Gagal membaca link: {e}"

# Inisialisasi riwayat chat
if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# Kotak Input Chat
if prompt := st.chat_input("Tanya apa saja, atau bahas file/foto/link di samping..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
        if gambar:
            st.image(gambar, width=250)

    with st.chat_message("assistant"):
        with st.spinner("Sedang berpikir & mencari data..."):
            konteks_tambahan = ""

            # Cek apakah ada dokumen diupload
            if dokumen:
                isi_dok = baca_dokumen(dokumen)
                konteks_tambahan += f"\n\n[ISI DOKUMEN '{dokumen.name}']:\n{isi_dok}"

            # Cek apakah ada link dimasukkan
            if link_url:
                isi_web = baca_link(link_url)
                konteks_tambahan += f"\n\n[ISI LINK {link_url}]:\n{isi_web}"

            # Cek apakah pencarian internet aktif (dan tidak sedang kirim foto)
            if pakai_internet and tavily_key and not gambar:
                try:
                    tavily = TavilyClient(api_key=tavily_key)
                    hasil_cari = tavily.search(query=prompt, max_results=3)
                    info_web = "\n".join([f"- {r['title']}: {r['content']} ({r['url']})" for r in hasil_cari["results"]])
                    konteks_tambahan += f"\n\n[HASIL PENCARIAN INTERNET TERBARU]:\n{info_web}"
                except Exception:
                    pass

            # JIKA ADA FOTO: Gunakan model Vision Groq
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
            # JIKA TEKS / DOKUMEN / LINK / INTERNET: Gunakan model teks pintar
            else:
                pesan_kirim = [
                    {"role": "system", "content": "Kamu adalah Jose AI, asisten cerdas berbahasa Indonesia. Gunakan data konteks dokumen, link, atau hasil internet yang diberikan agar jawabanmu akurat dan up-to-date."}
                ]
                for m in st.session_state.messages[:-1]:
                    pesan_kirim.append({"role": m["role"], "content": m["content"]})
                
                pesan_kirim.append({"role": "user", "content": f"{prompt}{konteks_tambahan}"})

                balasan = client.chat.completions.create(
                    model="openai/gpt-oss-120b",
                    messages=pesan_kirim
                )

            jawaban = balasan.choices[0].message.content
            st.markdown(jawaban)

    st.session_state.messages.append({"role": "assistant", "content": jawaban})

# --- AUTO SCROLL KE PESAN TERBARU (BARIS PALING BAWAH) ---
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
