import json
import urllib.parse
import urllib.request
import streamlit as st

st.set_page_config(page_title="Etalase Dealer", page_icon="🏍️", layout="wide")


def resolve_url(base_catalog_url: str, path_or_url: str) -> str:
    if not path_or_url:
        return ""
    if path_or_url.startswith("http://") or path_or_url.startswith("https://"):
        return path_or_url
    if base_catalog_url.startswith("http"):
        if "/catalogs/" in base_catalog_url:
            prefix = base_catalog_url.rsplit("/catalogs/", 1)[0]
            return f"{prefix}/catalogs/{path_or_url.lstrip('/')}"
        prefix = base_catalog_url.rsplit("/", 1)[0]
        return f"{prefix}/{path_or_url.lstrip('/')}"
    return path_or_url


@st.cache_data(ttl=60)
def load_catalog(source: str) -> dict:
    if not source:
        return {}
    if source.startswith("http://") or source.startswith("https://"):
        with urllib.request.urlopen(source, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))
    with open(source, "r", encoding="utf-8") as f:
        return json.load(f)


def rupiah(n: int) -> str:
    return "Rp" + f"{int(n or 0):,}".replace(",", ".")


@st.dialog("Galeri & Detail Unit", width="large")
def open_unit_modal(unit: dict, base_url: str, dealer: dict):
    photos = [resolve_url(base_url, p) for p in (unit.get("photos") or [])[:9]]
    if photos:
        idx = st.radio("Pilih foto", list(range(len(photos))), horizontal=True, format_func=lambda i: f"#{i+1}")
        st.image(photos[idx], use_container_width=True)
    st.markdown(f"### {unit.get('title', '')} — `{rupiah(unit.get('price', 0))}`")
    st.write(
        f"Tahun: **{unit.get('year','-')}** | Surat: **{unit.get('documents','-')}** | "
        f"Pajak: **{unit.get('tax','-')}** | Lokasi: **{unit.get('location','-')}**"
    )
    if unit.get("notes"):
        st.info(unit["notes"])
    wa_num = unit.get("whatsapp") or dealer.get("whatsapp", "")
    msg = urllib.parse.quote(f"Halo {dealer.get('name','')}, saya tertarik dengan {unit.get('title','')}")
    st.link_button("Chat WhatsApp Sekarang", f"https://wa.me/{wa_num}?text={msg}", use_container_width=True)


DEFAULT_CATALOG_URL = st.secrets.get("CATALOG_URL", "")
source = st.sidebar.text_input("Sumber catalog.json (URL/path)", value=DEFAULT_CATALOG_URL)
data = load_catalog(source)

if not data:
    st.info("Set `CATALOG_URL` di Streamlit Secrets atau masukkan URL `catalog.json` di sidebar.")
    st.stop()

dealer = data.get("dealer", {})
units = data.get("units", [])
accent = dealer.get("accent_hex", "#f59e0b")
banner_url = resolve_url(source, dealer.get("banner_url", ""))
logo_url = resolve_url(source, dealer.get("logo_url", ""))

st.markdown(
    f"""
    <style>
      .hero {{position:relative;border-radius:14px;overflow:hidden;border:1px solid #2b3544;border-bottom:4px solid {accent};margin-bottom:18px;background:#141920}}
      .hero-bg {{width:100%;height:210px;object-fit:cover;opacity:.38;display:block}}
      .hero-inner {{position:relative;padding:20px 24px;display:flex;align-items:center;gap:16px;margin-top:-150px}}
      .hero-logo {{width:74px;height:74px;border-radius:12px;object-fit:cover;border:2px solid {accent};background:#0f1318}}
      .card-box {{background:#141920;border:1px solid #26303d;border-radius:12px;padding:14px;margin-bottom:16px}}
      .price-txt {{color:{accent};font-size:1.25rem;font-weight:800}}
    </style>
    <div class="hero">
      {f'<img class="hero-bg" src="{banner_url}">' if banner_url else '<div style="height:150px"></div>'}
      <div class="hero-inner">
        {f'<img class="hero-logo" src="{logo_url}">' if logo_url else ''}
        <div>
          <div style="font-size:1.6rem;font-weight:800;color:#fff">{dealer.get("name","KATALOG DEALER")}</div>
          <div style="color:#cbd5e1">{dealer.get("tagline","")} · {dealer.get("city","")}</div>
        </div>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

f1, f2, f3 = st.columns([2, 1, 1])
q = f1.text_input("Cari merek / model", placeholder="Beat, Vario, Xmax...")
brands = ["Semua"] + sorted({u.get("brand", "") for u in units if u.get("brand")})
brand_sel = f2.selectbox("Merek", brands)
max_price = max([int(u.get("price") or 0) for u in units] or [10000000])
price_limit = f3.slider("Batas harga", min_value=0, max_value=max_price, value=max_price, step=500000)

filtered = [
    u for u in units
    if (not q or q.lower() in f"{u.get('title','')} {u.get('location','')} {u.get('notes','')}".lower())
    and (brand_sel == "Semua" or u.get("brand") == brand_sel)
    and int(u.get("price") or 0) <= price_limit
]

cols = st.columns(3)
for i, u in enumerate(filtered):
    photos = [resolve_url(source, p) for p in (u.get("photos") or [])[:9]]
    wa_num = u.get("whatsapp") or dealer.get("whatsapp", "")
    msg = urllib.parse.quote(f"Halo {dealer.get('name','')}, saya tertarik dengan {u.get('title','')}")
    with cols[i % 3]:
        st.markdown('<div class="card-box">', unsafe_allow_html=True)
        if photos:
            st.image(photos[0], use_container_width=True)
        st.markdown(f"**{u.get('title','Unit')}** · `{u.get('year','-')}`")
        st.markdown(f'<div class="price-txt">{rupiah(u.get("price", 0))}</div>', unsafe_allow_html=True)
        st.caption(f"{u.get('location','-')} • {u.get('documents','-')} • {len(photos)}/9 foto")
        c1, c2 = st.columns(2)
        c1.link_button("WhatsApp", f"https://wa.me/{wa_num}?text={msg}", use_container_width=True)
        if c2.button("Detail & Galeri", key=f"u_{u.get('id', i)}", use_container_width=True):
            open_unit_modal(u, source, dealer)
        st.markdown("</div>", unsafe_allow_html=True)
