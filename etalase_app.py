import html
import json
import re
import urllib.parse
import urllib.request
import streamlit as st

st.set_page_config(
    page_title="PASAR MOTOR DEPOK — Etalase Resmi",
    page_icon="🏍️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

DEFAULT_WA = "628986060661"
DEFAULT_ADDRESS = "Jl. H. Rijin No. 47B RT. 003 RW. 011, Tugu, Cimanggis, Depok, Jawa Barat 16451"


def clean_phone(phone: str, fallback: str = DEFAULT_WA) -> str:
    digits = re.sub(r"\D", "", phone or "")
    if digits.startswith("0"):
        digits = "62" + digits[1:]
    return digits or fallback


def resolve_url(base_catalog_url: str, path_or_url: str) -> str:
    if not path_or_url:
        return ""
    raw = str(path_or_url).strip()
    if raw.startswith("http://") or raw.startswith("https://"):
        return raw
    rel = raw.lstrip("/")
    if base_catalog_url.startswith("http://") or base_catalog_url.startswith("https://"):
        if "/catalogs/" in base_catalog_url:
            prefix = base_catalog_url.rsplit("/catalogs/", 1)[0]
            if rel.startswith("catalogs/"):
                return f"{prefix}/{rel}"
            return f"{prefix}/catalogs/{rel}"
        prefix = base_catalog_url.rsplit("/", 1)[0]
        return f"{prefix}/{rel}"
    return raw


@st.cache_data(ttl=60, show_spinner=False)
def load_catalog(source: str) -> dict:
    if not source:
        return {}
    src = source.strip()
    if src.startswith("http://") or src.startswith("https://"):
        req = urllib.request.Request(src, headers={"User-Agent": "MotorLead-Etalase/1.0"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            return json.loads(resp.read().decode("utf-8"))
    with open(src, "r", encoding="utf-8") as f:
        return json.load(f)


def rupiah(n) -> str:
    try:
        return "Rp" + f"{int(n or 0):,}".replace(",", ".")
    except Exception:
        return "Rp0"


def wa_link(phone: str, dealer_name: str, unit_title: str, price_text: str = "") -> str:
    num = clean_phone(phone)
    detail = f" ({price_text})" if price_text else ""
    msg = urllib.parse.quote(
        f"Halo {dealer_name}, saya tertarik dengan unit {unit_title}{detail}. Apakah masih tersedia?"
    )
    return f"https://wa.me/{num}?text={msg}"


def wa_svg_icon() -> str:
    return (
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">'
        '<path d="M20.52 3.48A11.82 11.82 0 0 0 12.07 0C5.5 0 .16 5.34.16 11.9c0 2.1.55 4.15 1.6 5.96L0 24l6.33-1.66a11.86 11.86 0 0 0 5.74 1.46h.01c6.56 0 11.9-5.34 11.9-11.9 0-3.18-1.24-6.17-3.46-8.42zm-8.45 18.37h-.01a9.87 9.87 0 0 1-5.03-1.38l-.36-.21-3.76.99 1-3.66-.24-.38a9.86 9.86 0 0 1-1.51-5.27c0-5.45 4.44-9.89 9.9-9.89 2.64 0 5.12 1.03 6.99 2.9a9.83 9.83 0 0 1 2.9 7c0 5.45-4.44 9.89-9.9 9.89zm5.43-7.4c-.3-.15-1.76-.87-2.03-.97-.27-.1-.47-.15-.67.15-.2.3-.77.97-.95 1.17-.17.2-.35.22-.65.07-.3-.15-1.26-.46-2.4-1.48-.89-.79-1.49-1.77-1.66-2.07-.17-.3-.02-.46.13-.61.13-.13.3-.35.45-.52.15-.17.2-.3.3-.5.1-.2.05-.37-.02-.52-.07-.15-.67-1.62-.92-2.22-.24-.58-.49-.5-.67-.51h-.57c-.2 0-.52.07-.8.37-.27.3-1.05 1.02-1.05 2.5 0 1.47 1.07 2.9 1.22 3.1.15.2 2.11 3.22 5.11 4.52.71.31 1.27.49 1.7.63.72.23 1.37.2 1.89.12.58-.09 1.76-.72 2.01-1.41.25-.7.25-1.3.17-1.42-.07-.12-.27-.2-.57-.35z"/>'
        "</svg>"
    )


@st.dialog("Detail & Galeri Unit", width="large")
def open_unit_modal(unit: dict, base_url: str, dealer: dict):
    photos = [resolve_url(base_url, p) for p in (unit.get("photos") or [])[:9]]
    uid = unit.get("id", "x")
    state_key = f"modal_photo_idx_{uid}"
    if state_key not in st.session_state:
        st.session_state[state_key] = 0

    title = unit.get("title") or "Unit Motor"
    price_str = rupiah(unit.get("price", 0))
    dealer_name = dealer.get("name") or "PASAR MOTOR DEPOK"
    wa_num = unit.get("whatsapp") or dealer.get("whatsapp") or DEFAULT_WA

    if photos:
        idx = st.session_state[state_key] % len(photos)
        st.session_state[state_key] = idx

        col_l, col_img, col_r = st.columns([0.9, 10.2, 0.9], vertical_alignment="center")
        with col_l:
            if len(photos) > 1 and st.button("◀", key=f"prev_{uid}", use_container_width=True, help="Foto sebelumnya"):
                st.session_state[state_key] = (idx - 1) % len(photos)
                st.rerun()
        with col_img:
            st.markdown(
                f'<div class="modal-frame"><img src="{html.escape(photos[idx])}" alt="{html.escape(title)}"></div>',
                unsafe_allow_html=True,
            )
            st.caption(f"Foto {idx + 1} dari {len(photos)} — gunakan tombol ◀ ▶ untuk geser")
        with col_r:
            if len(photos) > 1 and st.button("▶", key=f"next_{uid}", use_container_width=True, help="Foto berikutnya"):
                st.session_state[state_key] = (idx + 1) % len(photos)
                st.rerun()
    else:
        st.info("Belum ada foto untuk unit ini.")

    st.markdown(
        f"""
        <div class="modal-head">
          <div>
            <div class="modal-title">{html.escape(title)}</div>
            <div class="modal-sub">Tahun {html.escape(str(unit.get('year') or '-'))} · {html.escape(unit.get('location') or dealer.get('city') or '-')}</div>
          </div>
          <div class="modal-price">{html.escape(price_str)}</div>
        </div>
        <div class="spec-grid">
          <div class="spec-item"><span>Kondisi</span><strong>{html.escape(unit.get('condition') or '-')}</strong></div>
          <div class="spec-item"><span>Surat</span><strong>{html.escape(unit.get('documents') or '-')}</strong></div>
          <div class="spec-item"><span>Pajak</span><strong>{html.escape(unit.get('tax') or '-')}</strong></div>
          <div class="spec-item"><span>Lokasi</span><strong>{html.escape(unit.get('location') or '-')}</strong></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if unit.get("notes"):
        st.markdown(f'<div class="notes-box">{html.escape(unit["notes"])}</div>', unsafe_allow_html=True)

    href = wa_link(wa_num, dealer_name, title, price_str)
    st.markdown(
        f'<a class="wa-cta-lg" href="{html.escape(href)}" target="_blank" rel="noopener noreferrer">'
        f'{wa_svg_icon()}<span>Chat WhatsApp Sekarang</span></a>',
        unsafe_allow_html=True,
    )


secret_url = st.secrets.get("CATALOG_URL", "")
with st.sidebar:
    st.markdown("### Pengaturan Katalog")
    source_url = st.text_input("Sumber catalog.json (URL)", value=secret_url)
    if st.button("Refresh Data Sekarang", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

data = load_catalog(source_url)
if not data:
    st.warning("Set `CATALOG_URL` di Streamlit Secrets atau masukkan URL `catalog.json` di sidebar.")
    st.stop()

dealer = data.get("dealer", {})
units = data.get("units", [])
accent = dealer.get("accent_hex") or "#f59e0b"
dealer_name = dealer.get("name") or "PASAR MOTOR DEPOK"
tagline = dealer.get("tagline") or "Jual Beli Motor Transparan, Bukan Akal-Akalan."
city = dealer.get("city") or "Depok"
banner_url = resolve_url(source_url, dealer.get("banner_url", ""))
logo_url = resolve_url(source_url, dealer.get("logo_url", ""))

st.markdown(
    f"""
    <style>
      :root {{
        --bg: #0c0f14;
        --surface: #141922;
        --surface-2: #1b2230;
        --line: #2a3446;
        --ink: #f1f5f9;
        --muted: #94a3b8;
        --accent: {accent};
      }}

      /* Full-bleed layout & layer background otomotif transparan */
      .stApp {{
        background: var(--bg);
        color: var(--ink);
      }}
      .stApp::before {{
        content: "";
        position: fixed;
        inset: 0;
        pointer-events: none;
        z-index: 0;
        opacity: 0.045;
        background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='240' height='240' viewBox='0 0 240 240'%3E%3Cg fill='none' stroke='%23f59e0b' stroke-width='1.4'%3E%3Ccircle cx='60' cy='140' r='28'/%3E%3Ccircle cx='180' cy='140' r='28'/%3E%3Cpath d='M60 140 L108 92 L156 92 L180 140 M108 92 L128 140'/%3E%3Cpath d='M24 196 L216 196' stroke-dasharray='7 7'/%3E%3C/g%3E%3C/svg%3E");
        background-repeat: repeat;
      }}
      .block-container {{
        max-width: 100% !important;
        padding: 0 0 56px 0 !important;
        position: relative;
        z-index: 1;
      }}
      [data-testid="stHeader"] {{
        background: transparent;
      }}

      /* Banner ala YouTube (penuh kiri-kanan, bersih tanpa menumpuk logo) */
      .yt-banner-wrap {{
        width: 100%;
        height: 250px;
        background: #10141b;
        border-bottom: 3px solid var(--accent);
        overflow: hidden;
      }}
      .yt-banner-wrap img {{
        width: 100%;
        height: 100%;
        object-fit: cover;
        object-position: center;
        display: block;
      }}
      .yt-banner-fallback {{
        width: 100%;
        height: 100%;
        background: linear-gradient(120deg, #11161f 0%, #1d2533 65%, #2b1f0d 100%);
      }}

      /* Brand bar terpisah di bawah banner */
      .yt-brand-shell {{
        max-width: 1280px;
        margin: 0 auto;
        padding: 20px 24px 10px 24px;
      }}
      .yt-brand-bar {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 20px;
        flex-wrap: wrap;
        background: var(--surface);
        border: 1px solid var(--line);
        border-radius: 14px;
        padding: 18px 22px;
      }}
      .yt-brand-left {{
        display: flex;
        align-items: center;
        gap: 18px;
        min-width: 280px;
        flex: 1;
      }}
      .yt-logo {{
        width: 84px;
        height: 84px;
        border-radius: 14px;
        object-fit: contain;
        background: #0d1117;
        border: 2px solid var(--accent);
        padding: 4px;
        flex-shrink: 0;
      }}
      .yt-title {{
        font-size: 1.65rem;
        font-weight: 800;
        color: #ffffff;
        line-height: 1.15;
        margin: 0;
      }}
      .yt-tagline {{
        color: var(--accent);
        font-weight: 600;
        margin: 4px 0;
        font-size: 0.98rem;
      }}
      .yt-address {{
        color: var(--muted);
        font-size: 0.86rem;
      }}
      .yt-brand-right {{
        display: flex;
        align-items: center;
        gap: 12px;
        flex-wrap: wrap;
      }}
      .stat-chip {{
        background: var(--surface-2);
        border: 1px solid var(--line);
        border-radius: 10px;
        padding: 8px 14px;
        font-size: 0.88rem;
        color: #e2e8f0;
      }}

      /* Konten utama */
      .catalog-shell {{
        max-width: 1280px;
        margin: 0 auto;
        padding: 8px 24px 0 24px;
      }}
      .unit-card {{
        background: var(--surface);
        border: 1px solid var(--line);
        border-radius: 14px;
        overflow: hidden;
        margin-bottom: 18px;
      }}
      .unit-thumb-wrap {{
        aspect-ratio: 4 / 3;
        width: 100%;
        background: #0e1218;
        overflow: hidden;
      }}
      .unit-thumb-wrap img {{
        width: 100%;
        height: 100%;
        object-fit: cover;
        display: block;
      }}
      .unit-body {{
        padding: 14px 16px 10px 16px;
      }}
      .unit-title {{
        font-size: 1.05rem;
        font-weight: 700;
        color: #ffffff;
        margin-bottom: 4px;
      }}
      .unit-price {{
        font-size: 1.25rem;
        font-weight: 800;
        color: var(--accent);
        margin-bottom: 6px;
      }}
      .unit-meta {{
        font-size: 0.84rem;
        color: var(--muted);
      }}
      .wa-cta, .wa-cta-lg {{
        display: inline-flex;
        align-items: center;
        justify-content: center;
        gap: 8px;
        background: #16a34a;
        color: #ffffff !important;
        text-decoration: none;
        font-weight: 700;
        border-radius: 9px;
      }}
      .wa-cta {{
        width: 100%;
        padding: 9px 12px;
        font-size: 0.9rem;
      }}
      .wa-cta-lg {{
        width: 100%;
        padding: 12px 16px;
        font-size: 1rem;
        margin-top: 10px;
      }}
      .wa-cta:hover, .wa-cta-lg:hover {{
        background: #15803d;
      }}

      /* Modal galeri & detail */
      .modal-frame {{
        border-radius: 12px;
        overflow: hidden;
        border: 1px solid var(--line);
        background: #0b0e14;
      }}
      .modal-frame img {{
        width: 100%;
        max-height: 460px;
        object-fit: contain;
        display: block;
      }}
      .modal-head {{
        display: flex;
        justify-content: space-between;
        align-items: flex-start;
        gap: 12px;
        margin: 12px 0;
        flex-wrap: wrap;
      }}
      .modal-title {{
        font-size: 1.35rem;
        font-weight: 800;
        color: #fff;
      }}
      .modal-sub {{
        color: var(--muted);
        font-size: 0.9rem;
      }}
      .modal-price {{
        font-size: 1.4rem;
        font-weight: 800;
        color: var(--accent);
      }}
      .spec-grid {{
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
        gap: 10px;
        margin-bottom: 12px;
      }}
      .spec-item {{
        background: var(--surface-2);
        border: 1px solid var(--line);
        border-radius: 10px;
        padding: 10px 12px;
      }}
      .spec-item span {{
        display: block;
        font-size: 0.78rem;
        color: var(--muted);
      }}
      .spec-item strong {{
        font-size: 0.95rem;
        color: #fff;
      }}
      .notes-box {{
        background: #10151d;
        border-left: 3px solid var(--accent);
        padding: 12px 14px;
        border-radius: 8px;
        color: #e2e8f0;
        font-size: 0.92rem;
      }}
    </style>
    """,
    unsafe_allow_html=True,
)

# 1. Banner penuh kiri-kanan
if banner_url:
    st.markdown(
        f'<div class="yt-banner-wrap"><img src="{html.escape(banner_url)}" alt="Banner {html.escape(dealer_name)}"></div>',
        unsafe_allow_html=True,
    )
else:
    st.markdown('<div class="yt-banner-wrap"><div class="yt-banner-fallback"></div></div>', unsafe_allow_html=True)

# 2. Brand bar terpisah ala YouTube (logo + info + WhatsApp)
logo_html = (
    f'<img class="yt-logo" src="{html.escape(logo_url)}" alt="Logo {html.escape(dealer_name)}">'
    if logo_url
    else ""
)
header_wa_href = wa_link(dealer.get("whatsapp") or DEFAULT_WA, dealer_name, "katalog unit motor")

st.markdown(
    f"""
    <div class="yt-brand-shell">
      <div class="yt-brand-bar">
        <div class="yt-brand-left">
          {logo_html}
          <div>
            <h1 class="yt-title">{html.escape(dealer_name)}</h1>
            <div class="yt-tagline">{html.escape(tagline)}</div>
            <div class="yt-address">{html.escape(DEFAULT_ADDRESS)} · {html.escape(city)}</div>
          </div>
        </div>
        <div class="yt-brand-right">
          <div class="stat-chip"><strong>{len(units)}</strong> Unit Ready</div>
          <a class="wa-cta" style="width:auto;padding:10px 16px;" href="{html.escape(header_wa_href)}" target="_blank" rel="noopener noreferrer">
            {wa_svg_icon()}<span>Chat WhatsApp Sekarang</span>
          </a>
        </div>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# 3. Filter & sorting
st.markdown('<div class="catalog-shell">', unsafe_allow_html=True)
f1, f2, f3, f4 = st.columns([2.2, 1.2, 1.4, 1.2])
q = f1.text_input("Cari unit / lokasi", placeholder="Contoh: Beat, Vario, Xmax, Depok...")
brands = ["Semua"] + sorted({(u.get("brand") or "").strip() for u in units if (u.get("brand") or "").strip()})
brand_sel = f2.selectbox("Merek", brands)
prices = [int(u.get("price") or 0) for u in units] or [10_000_000]
max_price = max(max(prices), 1_000_000)
price_limit = f3.slider("Batas harga", min_value=0, max_value=max_price, value=max_price, step=500_000)
sort_by = f4.selectbox("Urutkan", ["Terbaru", "Harga Terendah", "Harga Tertinggi"])

filtered = [
    u
    for u in units
    if (
        not q
        or q.lower()
        in f"{u.get('title','')} {u.get('location','')} {u.get('documents','')} {u.get('notes','')}".lower()
    )
    and (brand_sel == "Semua" or (u.get("brand") or "").strip() == brand_sel)
    and int(u.get("price") or 0) <= price_limit
]

if sort_by == "Harga Terendah":
    filtered.sort(key=lambda x: int(x.get("price") or 0))
elif sort_by == "Harga Tertinggi":
    filtered.sort(key=lambda x: int(x.get("price") or 0), reverse=True)

st.caption(f"Menampilkan {len(filtered)} dari {len(units)} unit")

if not filtered:
    st.info("Tidak ada unit yang cocok dengan filter saat ini.")
else:
    cols = st.columns(3)
    for i, u in enumerate(filtered):
        photos = [resolve_url(source_url, p) for p in (u.get("photos") or [])[:9]]
        title = u.get("title") or "Unit Motor"
        price_num = int(u.get("price") or 0)
        price_str = rupiah(price_num)
        wa_num = u.get("whatsapp") or dealer.get("whatsapp") or DEFAULT_WA
        href = wa_link(wa_num, dealer_name, title, price_str)

        with cols[i % 3]:
            st.markdown('<div class="unit-card">', unsafe_allow_html=True)
            if photos:
                st.markdown(
                    f'<div class="unit-thumb-wrap"><img src="{html.escape(photos[0])}" alt="{html.escape(title)}"></div>',
                    unsafe_allow_html=True,
                )
            else:
                st.markdown('<div class="unit-thumb-wrap"></div>', unsafe_allow_html=True)

            st.markdown(
                f"""
                <div class="unit-body">
                  <div class="unit-title">{html.escape(title)} · {html.escape(str(u.get('year') or '-'))}</div>
                  <div class="unit-price">{html.escape(price_str)}</div>
                  <div class="unit-meta">
                    {html.escape(u.get('location') or city)} · {html.escape(u.get('documents') or '-')} · {len(photos)}/9 foto
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            c_btn1, c_btn2 = st.columns(2)
            with c_btn1:
                st.markdown(
                    f'<a class="wa-cta" href="{html.escape(href)}" target="_blank" rel="noopener noreferrer">'
                    f'{wa_svg_icon()}<span>WhatsApp</span></a>',
                    unsafe_allow_html=True,
                )
            with c_btn2:
                if st.button("Detail & Galeri", key=f"detail_{u.get('id', i)}", use_container_width=True):
                    open_unit_modal(u, source_url, dealer)
            st.markdown("</div>", unsafe_allow_html=True)

st.markdown("</div>", unsafe_allow_html=True)
