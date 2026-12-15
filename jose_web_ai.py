import streamlit as st
from groq import Groq

st.title("Jose AI Assistant")

# Mengambil API Key dengan aman (tidak error meski belum ada file secrets.toml)
api_key = ""
try:
    api_key = st.secrets["GROQ_API_KEY"]
except Exception:
    api_key = st.sidebar.text_input("Masukkan Groq API Key:", type="password")

if not api_key:
    st.info("Masukkan API Key di menu samping (kiri) untuk mulai mengobrol.")
    st.stop()

client = Groq(api_key=api_key)

# Menyimpan riwayat obrolan di sesi browser pengguna
if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "system", "content": "Kamu adalah asisten AI pribadi buatan Jose yang ramah dan membantu."}
    ]

# Menampilkan riwayat chat ke layar web (kecuali pesan system)
for msg in st.session_state.messages:
    if msg["role"] != "system":
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

# Kotak input chat di bagian bawah web
if prompt := st.chat_input("Ketik pesanmu di sini..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        balasan = client.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=st.session_state.messages
        )
        jawaban = balasan.choices[0].message.content
        st.markdown(jawaban)

    st.session_state.messages.append({"role": "assistant", "content": jawaban})
