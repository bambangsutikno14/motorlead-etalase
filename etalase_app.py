import html
import json
import re
import urllib.parse
import urllib.request
import streamlit as st

st.set_page_config(
    page_title="PASAR MOTOR DEPOK — Showroom Resmi",
    page_icon="🏍️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

DEFAULT_WA = "628986060661"
DEFAULT_ADDRESS = "Jl. H. Rijin No. 47B RT. 003 RW. 011, Tugu, Cimanggis, Depok, Jawa Barat 16451"

WALKAROUND_SLOTS = [
    "Depan",
    "Belakang",
    "Kanan",
    "Kiri",
    "Speedometer/KM",
    "Mesin/CVT",
    "Ban/Velg",
    "BPKB/STNK",
    "Detail/Minus",
]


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


def with_cache_buster(url: str, version: str) -> str:
    if not url or not version:
        return url
    sep = "&" if "?" in url else "?"
    return f"{url}{sep}v={urllib.parse.quote(str(version))}"


def is_unit_sold(unit: dict) -> bool:
    if bool(unit.get("sold") or unit.get("is_sold")):
        return True
    status = str(unit.get("status") or "").strip().lower()
    return status in {"sold", "terjual", "laku"}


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


def wa_link(phone: str, dealer_name: str, unit_title: str, price_text: str = "", sold: bool = False) -> str:
    num = clean_phone(phone)
    detail = f" ({price_text})" if price_text else ""
    if sold:
        msg = urllib.parse.quote(
            f"Halo {dealer_name}, unit {unit_title}{detail} sudah terjual. Apakah ada unit serupa yang ready?"
        )
    else:
        msg = urllib.parse.quote(
            f"Halo {dealer_name}, saya tertarik dengan unit {unit_title}{detail}. Apakah masih tersedia?"
        )
    return f"https://wa.me/{num}?text={msg}"


def wa_svg_icon() -> str:
    return (
        '<svg width="15" height="15" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">'
        '<path d="M20.52 3.48A11.82 11.82 0 0 0 12.07 0C5.5 0 .16 5.34.16 11.9c0 2.1.55 4.15 1.6 5.96L0 24l6.33-1.66a11.86 11.86 0 0 0 5.74 1.46h.01c6.56 0 11.9-5.34 11.9-11.9 0-3.18-1.24-6.17-3.46-8.42zm-8.45 18.37h-.01a9.87 9.87 0 0 1-5.03-1.38l-.36-.21-3.76.99 1-3.66-.24-.38a9.86 9.86 0 0 1-1.51-5.27c0-5.45 4.44-9.89 9.9-9.89 2.64 0 5.12 1.03 6.99 2.9a9.83 9.83 0 0 1 2.9 7c0 5.45-4.44 9.89-9.9 9.89zm5.43-7.4c-.3-.15-1.76-.87-2.03-.97-.27-.1-.47-.15-.67.15-.2.3-.77.97-.95 1.17-.17.2-.35.22-.65.07-.3-.15-1.26-.46-2.4-1.48-.89-.79-1.49-1.77-1.66-2.07-.17-.3-.02-.46.13-.61.13-.13.3-.35.45-.52.15-.17.2-.3.3-.5.1-.2.05-.37-.02-.52-.07-.15-.67-1.62-.92-2.22-.24-.58-.49-.5-.67-.51h-.57c-.2 0-.52.07-.8.37-.27.3-1.05 1.02-1.05 2.5 0 1.47 1.07 2.9 1.22 3.1.15.2 2.11 3.22 5.11 4.52.71.31 1.27.49 1.7.63.72.23 1.37.2 1.89.12.58-.09 1.76-.72 2.01-1.41.25-.7.25-1.3.17-1.42-.07-.12-.27-.2-.57-.35z"/>'
        "</svg>"
    )


def render_quick_chips() -> str:
    options = ["Semua", "Ready", "Terjual", "Matic", "Bebek/Sport", "Pajak Hidup", "< Rp10 Juta"]
    if hasattr(st, "pills"):
        return st.pills("Filter cepat", options, default="Semua", key="quick_chip") or "Semua"
    return st.radio("Filter cepat", options, horizontal=True, key="quick_chip")


@st.dialog("Detail & Galeri Unit", width="large")
def open_unit_modal(unit: dict, base_url: str, dealer: dict, version: str):
    photos = [
        with_cache_buster(resolve_url(base_url, p), version)
        for p in (unit.get("photos") or [])[:9]
    ]
    uid = re.sub(r"\W+", "_", str(unit.get("id") or "x"))
    title = unit.get("title") or "Unit Motor"
    price_str = rupiah(unit.get("price", 0))
    dealer_name = dealer.get("name") or "PASAR MOTOR DEPOK"
    wa_num = unit.get("whatsapp") or dealer.get("whatsapp") or DEFAULT_WA
    sold = is_unit_sold(unit)
    sold_overlay = '<div class="sold-stamp-lg">TERJUAL</div>' if sold else ""

    if photos:
        default_src = html.escape(photos[0])
        slots = photos[:9]
        thumbs_html = "".join(
            f'<button type="button" class="collage-thumb {"is-active" if idx == 0 else ""}" '
            f'data-src="{html.escape(p)}" aria-label="{html.escape(WALKAROUND_SLOTS[idx])}">'
            f'<img src="{html.escape(p)}" alt="{html.escape(WALKAROUND_SLOTS[idx])}">'
            f'<span class="slot-label">{html.escape(WALKAROUND_SLOTS[idx])}</span></button>'
            for idx, p in enumerate(slots)
        )
        empty_slots = max(0, 9 - len(slots))
        thumbs_html += "".join(
            f'<div class="collage-empty" aria-hidden="true">'
            f'<span class="slot-label">{html.escape(WALKAROUND_SLOTS[len(slots) + j])}</span></div>'
            for j in range(empty_slots)
        )

        st.components.v1.html(
            f"""
            <div class="gallery-2col" id="wrap_{uid}">
              <div class="collage-grid" id="grid_{uid}">
                {thumbs_html}
              </div>
              <div class="collage-main-wrap">
                <div class="collage-main">
                  <img id="main_{uid}" src="{default_src}" alt="{html.escape(title)}">
                  {sold_overlay}
                  <div class="collage-badge" id="badge_{uid}">1 / {len(slots)} · {html.escape(WALKAROUND_SLOTS[0])}</div>
                </div>
              </div>
            </div>
            <style>
              * {{ box-sizing: border-box; }}
              body {{ margin: 0; background: transparent; }}
              .gallery-2col {{
                display: grid;
                grid-template-columns: minmax(0, 1fr) minmax(0, 2fr);
                gap: 12px;
                align-items: center;
                font-family: Inter, system-ui, sans-serif;
              }}
              .collage-grid {{
                display: grid;
                grid-template-columns: repeat(3, minmax(0, 1fr));
                grid-template-rows: repeat(3, minmax(0, 1fr));
                gap: 6px;
              }}
              .collage-thumb {{
                position: relative;
                padding: 0;
                border: 2px solid #273244;
                border-radius: 8px;
                overflow: hidden;
                background: #0b0e14;
                cursor: pointer;
                touch-action: manipulation;
                width: 100%;
                aspect-ratio: 1 / 1;
              }}
              .collage-thumb:hover, .collage-thumb.is-active {{
                border-color: #f59e0b;
              }}
              .collage-thumb img {{
                width: 100%;
                height: 100%;
                object-fit: cover;
                object-position: center;
                display: block;
              }}
              .collage-empty {{
                position: relative;
                border: 1px dashed #273244;
                border-radius: 8px;
                background: rgba(15, 20, 28, 0.72);
                aspect-ratio: 1 / 1;
              }}
              .slot-label {{
                position: absolute;
                left: 0;
                right: 0;
                bottom: 0;
                padding: 2px 4px;
                font-size: 9.5px;
                font-weight: 700;
                color: #f8fafc;
                background: rgba(11, 14, 19, 0.84);
                text-align: center;
                white-space: nowrap;
                overflow: hidden;
                text-overflow: ellipsis;
              }}
              .collage-main-wrap {{
                width: 100%;
                display: flex;
                justify-content: center;
                align-items: center;
              }}
              .collage-main {{
                position: relative;
                width: 100%;
                max-width: 440px;
                aspect-ratio: 1 / 1;
                border-radius: 12px;
                overflow: hidden;
                background: #0b0e14;
                border: 1px solid #273244;
              }}
              .collage-main img {{
                width: 100%;
                height: 100%;
                object-fit: cover;
                object-position: center;
                display: block;
              }}
              .sold-stamp-lg {{
                position: absolute;
                inset: 0;
                display: flex;
                align-items: center;
                justify-content: center;
                pointer-events: none;
                font-size: 3.1rem;
                font-weight: 900;
                letter-spacing: 0.14em;
                color: rgba(239, 68, 68, 0.48);
                border: 6px solid rgba(239, 68, 68, 0.48);
                border-radius: 14px;
                transform: rotate(-22deg) scale(0.86);
                text-transform: uppercase;
                background: rgba(11, 14, 19, 0.18);
              }}
              .collage-badge {{
                position: absolute;
                right: 10px;
                bottom: 10px;
                background: rgba(11, 14, 19, 0.84);
                color: #f8fafc;
                border: 1px solid rgba(245, 158, 11, 0.7);
                padding: 4px 10px;
                border-radius: 999px;
                font-size: 12px;
                font-weight: 700;
              }}
              @media (max-width: 768px) {{
                .gallery-2col {{
                  grid-template-columns: 1fr;
                  gap: 10px;
                }}
                .collage-main {{
                  max-width: 100%;
                }}
                .sold-stamp-lg {{
                  font-size: 2.1rem;
                }}
              }}
            </style>
            <script>
              (function() {{
                const labels = {json.dumps(WALKAROUND_SLOTS)};
                const root = document.getElementById("wrap_{uid}");
                const mainImg = document.getElementById("main_{uid}");
                const badge = document.getElementById("badge_{uid}");
                if (!root || !mainImg) return;
                const btns = Array.from(root.querySelectorAll(".collage-thumb"));
                btns.forEach((btn, idx) => {{
                  btn.addEventListener("click", () => {{
                    mainImg.src = btn.getAttribute("data-src");
                    btns.forEach((b) => b.classList.remove("is-active"));
                    btn.classList.add("is-active");
                    if (badge) badge.textContent = (idx + 1) + " / " + btns.length + " · " + (labels[idx] || "");
                  }});
                }});
              }})();
            </script>
            """,
            height=455,
            scrolling=False,
        )
    else:
        st.info("Belum ada foto untuk unit ini.")

    st.markdown(
        f"""
        <div class="modal-head">
          <div>
            <div class="modal-title">{html.escape(title)}</div>
            <div class="modal-sub">Tahun {html.escape(str(unit.get('year') or '-'))} · {html.escape(unit.get('location') or dealer.get('city') or '-')}</div>
          </div>
          <div class="modal-price">{"TERJUAL · " if sold else ""}{html.escape(price_str)}</div>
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

    href = wa_link(wa_num, dealer_name, title, price_str, sold=sold)
    cta_label = "Tanya Unit Serupa via WhatsApp" if sold else "Chat WhatsApp Sekarang"
    st.markdown(
        f'<a class="wa-cta-lg" href="{html.escape(href)}" target="_blank" rel="noopener noreferrer">'
        f'{wa_svg_icon()}<span>{html.escape(cta_label)}</span></a>',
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
published_v = str(data.get("published_at") or "")
accent = dealer.get("accent_hex") or "#f59e0b"
dealer_name = dealer.get("name") or "PASAR MOTOR DEPOK"
tagline = dealer.get("tagline") or "Jual Beli Motor Transparan, Bukan Akal-Akalan."
city = dealer.get("city") or "Depok"
dealer_address = dealer.get("address") or DEFAULT_ADDRESS

banner_url = with_cache_buster(resolve_url(source_url, dealer.get("banner_url", "")), published_v)
logo_url = with_cache_buster(resolve_url(source_url, dealer.get("logo_url", "")), published_v)
ready_count = sum(1 for u in units if not is_unit_sold(u))

st.markdown(
    f"""
    <style>
      :root {{
        --bg: #0b0e13;
        --surface: #131822;
        --surface-2: #1a2130;
        --line: #273244;
        --ink: #f8fafc;
        --muted: #e2e8f0;
        --accent: {accent};
      }}
      .stApp {{
        background: var(--bg);
        color: var(--ink);
        font-family: "Inter", system-ui, -apple-system, sans-serif;
        overflow-x: clip;
      }}
      .stApp::before {{
        content: "";
        position: fixed;
        inset: 0;
        pointer-events: none;
        z-index: 0;
        opacity: 0.04;
        background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='240' height='240' viewBox='0 0 240 240'%3E%3Cg fill='none' stroke='%23f59e0b' stroke-width='1.3'%3E%3Ccircle cx='60' cy='140' r='28'/%3E%3Ccircle cx='180' cy='140' r='28'/%3E%3Cpath d='M60 140 L108 92 L156 92 L180 140 M108 92 L128 140'/%3E%3Cpath d='M24 196 L216 196' stroke-dasharray='7 7'/%3E%3C/g%3E%3C/svg%3E");
      }}
      .block-container {{
        max-width: 100% !important;
        padding: 0 0 24px 0 !important;
        position: relative;
        z-index: 1;
      }}
      [data-testid="stHeader"] {{ background: transparent; }}

      /* Panel paling atas lebih ringkas & banner full-bleed auto-crop */
      .oem-hero {{
        position: relative;
        width: 100%;
        min-height: 170px;
        max-height: 205px;
        background: #0d1118;
        border-bottom: 3px solid var(--accent);
        overflow: hidden;
        display: flex;
        align-items: center;
      }}
      .oem-hero-bg {{
        position: absolute;
        inset: 0;
        width: 100%;
        height: 100%;
        object-fit: cover;
        object-position: center center;
        display: block;
      }}
      .oem-hero::after {{
        content: "";
        position: absolute;
        inset: 0;
        background: linear-gradient(90deg, rgba(11,14,19,0.78) 0%, rgba(11,14,19,0.42) 60%, rgba(11,14,19,0.75) 100%);
        pointer-events: none;
      }}
      .oem-hero-inner {{
        position: relative;
        z-index: 2;
        width: 100%;
        max-width: 1380px;
        margin: 0 auto;
        padding: 14px 28px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 16px;
        flex-wrap: wrap;
      }}
      .oem-floating-identity {{
        display: flex;
        align-items: center;
        gap: 16px;
        flex: 1;
        min-width: 280px;
      }}
      .oem-logo {{
        width: 78px;
        height: 78px;
        border-radius: 14px;
        object-fit: cover;
        border: 2px solid var(--accent);
        flex-shrink: 0;
      }}
      .oem-text-stack {{
        display: flex;
        flex-direction: column;
        gap: 3px;
        text-shadow: 0 2px 10px rgba(0, 0, 0, 0.9);
      }}
      .oem-title {{
        margin: 0;
        font-size: 1.95rem;
        font-weight: 900;
        color: #ffffff;
        line-height: 1.08;
      }}
      .oem-tagline {{ font-size: 0.98rem; font-weight: 700; color: var(--accent); }}
      .oem-address {{ font-size: 0.84rem; color: var(--muted); }}
      .oem-actions {{ display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }}
      .oem-pill {{
        background: rgba(11, 14, 19, 0.82);
        border: 1px solid rgba(245, 158, 11, 0.75);
        color: #f8fafc;
        padding: 8px 13px;
        border-radius: 9px;
        font-size: 0.85rem;
        font-weight: 700;
      }}

      .catalog-shell {{
        max-width: 1380px;
        margin: 0 auto;
        padding: 10px 28px 0 28px;
      }}

      /* Panel tengah 3x2 bisa digeser ke samping */
      .units-3x2-scroll {{
        display: grid;
        grid-auto-flow: column;
        grid-template-rows: repeat(2, auto);
        grid-auto-columns: calc((100% - 24px) / 3);
        gap: 12px;
        overflow-x: auto;
        scroll-snap-type: x mandatory;
        padding-bottom: 6px;
        scrollbar-width: thin;
      }}
      .unit-card {{
        scroll-snap-align: start;
        background: var(--surface);
        border: 1px solid var(--line);
        border-radius: 12px;
        overflow: hidden;
        display: flex;
        flex-direction: column;
      }}
      .unit-card:hover {{ border-color: var(--accent); }}
      .unit-thumb {{
        position: relative;
        width: 100%;
        aspect-ratio: 16 / 9;
        background: #0d1118;
        overflow: hidden;
      }}
      .unit-thumb img {{
        width: 100%;
        height: 100%;
        object-fit: cover;
        object-position: center;
        display: block;
      }}
      .sold-watermark {{
        position: absolute;
        inset: 0;
        display: flex;
        align-items: center;
        justify-content: center;
        pointer-events: none;
        background: rgba(11, 14, 19, 0.34);
      }}
      .sold-watermark span {{
        font-size: 1.55rem;
        font-weight: 900;
        letter-spacing: 0.16em;
        color: rgba(248, 113, 113, 0.65);
        border: 3px solid rgba(248, 113, 113, 0.65);
        padding: 3px 14px;
        border-radius: 10px;
        transform: rotate(-22deg);
        text-transform: uppercase;
      }}
      .unit-body {{ padding: 9px 11px 6px 11px; }}
      .unit-title {{ font-size: 0.94rem; font-weight: 700; color: #fff; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
      .unit-price {{ font-size: 1.08rem; font-weight: 800; color: var(--accent); line-height: 1.2; }}
      .unit-meta {{ font-size: 0.76rem; color: #94a3b8; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
      .unit-actions {{
        display: flex;
        gap: 6px;
        padding: 0 11px 9px 11px;
        align-items: center;
      }}
      .unit-detail-btn {{
        background: var(--surface-2);
        color: #f8fafc;
        border: 1px solid var(--line);
        border-radius: 8px;
        padding: 6px 9px;
        font-size: 0.78rem;
        font-weight: 700;
        cursor: pointer;
        white-space: nowrap;
      }}
      .unit-detail-btn:hover {{ border-color: var(--accent); }}

      .wa-cta, .wa-cta-lg {{
        display: inline-flex;
        align-items: center;
        justify-content: center;
        gap: 5px;
        background: #16a34a;
        color: #ffffff !important;
        text-decoration: none;
        font-weight: 700;
        border-radius: 8px;
      }}
      .wa-cta {{ flex: 1; padding: 6px 10px; font-size: 0.8rem; }}
      .wa-cta-lg {{ width: 100%; padding: 11px 16px; font-size: 0.98rem; margin-top: 8px; }}
      .wa-cta:hover, .wa-cta-lg:hover {{ background: #15803d; }}

      /* Panel Galeri Konsumen diperkecil ~50% */
      .customer-panel {{
        margin-top: 10px;
        background: var(--surface);
        border: 1px solid var(--line);
        border-radius: 11px;
        padding: 8px 12px;
        overflow: hidden;
      }}
      .customer-head {{
        display: flex;
        align-items: baseline;
        justify-content: space-between;
        gap: 8px;
        margin-bottom: 6px;
      }}
      .customer-head h2 {{ margin: 0; font-size: 0.92rem; font-weight: 800; color: #fff; }}
      .customer-head span {{ font-size: 0.72rem; color: #94a3b8; }}
      .marquee-viewport {{ width: 100%; overflow: hidden; }}
      .marquee-track {{
        display: flex;
        gap: 8px;
        width: max-content;
        animation: marquee-scroll 36s linear infinite;
      }}
      .marquee-viewport:hover .marquee-track {{ animation-play-state: paused; }}
      @keyframes marquee-scroll {{
        0% {{ transform: translateX(0); }}
        100% {{ transform: translateX(-50%); }}
      }}
      .handover-card {{
        flex: 0 0 132px;
        background: var(--surface-2);
        border: 1px solid var(--line);
        border-radius: 8px;
        overflow: hidden;
      }}
      .handover-card img {{
        width: 100%;
        height: 54px;
        object-fit: cover;
        display: block;
      }}
      .handover-blank {{
        width: 100%;
        height: 54px;
        background: repeating-linear-gradient(-45deg,#131822,#131822 7px,#192130 7px,#192130 14px);
        display: flex;
        align-items: center;
        justify-content: center;
        color: #64748b;
        font-size: 0.65rem;
        font-weight: 700;
      }}
      .handover-caption {{ padding: 4px 6px; }}
      .handover-title {{ font-size: 0.72rem; font-weight: 700; color: #fff; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
      .handover-sub {{ font-size: 0.64rem; color: #94a3b8; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}

      .modal-head {{ display: flex; justify-content: space-between; gap: 12px; margin: 8px 0; flex-wrap: wrap; }}
      .modal-title {{ font-size: 1.25rem; font-weight: 800; color: #fff; }}
      .modal-sub {{ color: #94a3b8; font-size: 0.85rem; }}
      .modal-price {{ font-size: 1.35rem; font-weight: 800; color: var(--accent); }}
      .spec-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: 8px; margin-bottom: 8px; }}
      .spec-item {{ background: var(--surface-2); border: 1px solid var(--line); border-radius: 9px; padding: 8px 10px; }}
      .spec-item span {{ display: block; font-size: 0.72rem; color: #94a3b8; }}
      .spec-item strong {{ font-size: 0.9rem; color: #fff; }}
      .notes-box {{ background: #0f141c; border-left: 3px solid var(--accent); padding: 9px 12px; border-radius: 8px; color: #e2e8f0; font-size: 0.88rem; }}

      @media (max-width: 768px) {{
        .oem-hero {{ min-height: 132px; max-height: 165px; }}
        .oem-hero-inner {{ padding: 10px 12px; gap: 8px; }}
        .oem-logo {{ width: 52px; height: 52px; border-radius: 10px; }}
        .oem-title {{ font-size: 1.18rem; }}
        .oem-tagline {{ font-size: 0.78rem; }}
        .oem-address {{ display: none; }}
        .catalog-shell {{ padding: 8px 10px 0 10px; }}
        .units-3x2-scroll {{
          grid-auto-columns: calc((100% - 10px) / 1.35);
          gap: 10px;
        }}
        .handover-card {{ flex: 0 0 110px; }}
      }}
    </style>
    """,
    unsafe_allow_html=True,
)

logo_html = (
    f'<img class="oem-logo" src="{html.escape(logo_url)}" alt="Logo {html.escape(dealer_name)}">'
    if logo_url
    else ""
)
bg_html = (
    f'<img class="oem-hero-bg" src="{html.escape(banner_url)}" alt="Banner {html.escape(dealer_name)}">'
    if banner_url
    else ""
)
header_wa_href = wa_link(dealer.get("whatsapp") or DEFAULT_WA, dealer_name, "katalog unit motor")

st.markdown(
    f"""
    <section class="oem-hero">
      {bg_html}
      <div class="oem-hero-inner">
        <div class="oem-floating-identity">
          {logo_html}
          <div class="oem-text-stack">
            <h1 class="oem-title">{html.escape(dealer_name)}</h1>
            <div class="oem-tagline">{html.escape(tagline)}</div>
            <div class="oem-address">{html.escape(dealer_address)}</div>
          </div>
        </div>
        <div class="oem-actions">
          <div class="oem-pill">{ready_count} Unit Ready</div>
          <a class="wa-cta" style="flex:0 0 auto;padding:8px 14px;" href="{html.escape(header_wa_href)}" target="_blank" rel="noopener noreferrer">
            {wa_svg_icon()}<span>Chat WhatsApp Sekarang</span>
          </a>
        </div>
      </div>
    </section>
    """,
    unsafe_allow_html=True,
)

st.markdown('<div class="catalog-shell">', unsafe_allow_html=True)

quick_chip = render_quick_chips()
f1, f2, f3, f4 = st.columns([2.2, 1.2, 1.4, 1.2])
q = f1.text_input("Cari unit / lokasi", placeholder="Contoh: Beat, Vario, Xmax, Depok...")
brands = ["Semua"] + sorted({(u.get("brand") or "").strip() for u in units if (u.get("brand") or "").strip()})
brand_sel = f2.selectbox("Merek", brands)
prices = [int(u.get("price") or 0) for u in units] or [10_000_000]
max_price = max(max(prices), 1_000_000)
price_limit = f3.slider("Batas harga", min_value=0, max_value=max_price, value=max_price, step=500_000)
sort_by = f4.selectbox("Urutkan", ["Terbaru", "Harga Terendah", "Harga Tertinggi"])


def match_quick_chip(u: dict) -> bool:
    sold = is_unit_sold(u)
    if quick_chip == "Ready":
        return not sold
    if quick_chip == "Terjual":
        return sold
    if quick_chip == "Semua":
        return True
    blob = f"{u.get('category','')} {u.get('type','')} {u.get('title','')} {u.get('brand','')}".lower()
    if quick_chip == "Matic":
        return any(k in blob for k in ("matic", "beat", "vario", "mio", "nmax", "xmax", "pcx", "scoopy", "fazzio"))
    if quick_chip == "Bebek/Sport":
        return any(k in blob for k in ("bebek", "sport", "cs1", "supra", "jupiter", "cbr", "r15", "vixion", "sonic"))
    if quick_chip == "Pajak Hidup":
        tax = f"{u.get('tax','')} {u.get('notes','')}".lower()
        return "hidup" in tax or ("mati" not in tax and "off" not in tax and "telat" not in tax)
    if quick_chip == "< Rp10 Juta":
        return int(u.get("price") or 0) < 10_000_000
    return True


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
    and match_quick_chip(u)
]

if sort_by == "Harga Terendah":
    filtered.sort(key=lambda x: int(x.get("price") or 0))
elif sort_by == "Harga Tertinggi":
    filtered.sort(key=lambda x: int(x.get("price") or 0), reverse=True)

st.caption(f"Menampilkan {len(filtered)} dari {len(units)} unit")

# Sinkronisasi tombol "Detail & Galeri" dari kartu 3x2 ke st.dialog
qp_unit = st.query_params.get("unit_modal", "")
if qp_unit:
    selected = next((u for u in units if str(u.get("id")) == str(qp_unit)), None)
    if selected:
        st.query_params.pop("unit_modal", None)
        open_unit_modal(selected, source_url, dealer, published_v)

if not filtered:
    st.info("Tidak ada unit yang cocok dengan filter saat ini.")
else:
    cards_html = []
    for i, u in enumerate(filtered):
        photos = [
            with_cache_buster(resolve_url(source_url, p), published_v)
            for p in (u.get("photos") or [])[:9]
        ]
        title = u.get("title") or "Unit Motor"
        price_num = int(u.get("price") or 0)
        price_str = rupiah(price_num)
        wa_num = u.get("whatsapp") or dealer.get("whatsapp") or DEFAULT_WA
        sold = is_unit_sold(u)
        href = wa_link(wa_num, dealer_name, title, price_str, sold=sold)
        uid_raw = html.escape(str(u.get("id", i)))

        thumb_img = (
            f'<img src="{html.escape(photos[0])}" alt="{html.escape(title)}">'
            if photos
            else '<div style="height:100%;display:flex;align-items:center;justify-content:center;color:#64748b;font-size:0.8rem;">Tanpa Foto</div>'
        )
        sold_wm = '<div class="sold-watermark"><span>TERJUAL</span></div>' if sold else ""
        price_display = f"TERJUAL · {price_str}" if sold else price_str
        btn_txt = "Serupa" if sold else "WhatsApp"

        cards_html.append(
            f"""
            <div class="unit-card">
              <div class="unit-thumb">
                {thumb_img}
                {sold_wm}
              </div>
              <div class="unit-body">
                <div class="unit-title">{html.escape(title)} · {html.escape(str(u.get('year') or '-'))}</div>
                <div class="unit-price">{html.escape(price_display)}</div>
                <div class="unit-meta">{html.escape(u.get('location') or city)} · {html.escape(u.get('documents') or '-')} · {len(photos)}/9</div>
              </div>
              <div class="unit-actions">
                <a class="wa-cta" href="{html.escape(href)}" target="_blank" rel="noopener noreferrer">{wa_svg_icon()}<span>{html.escape(btn_txt)}</span></a>
                <button type="button" class="unit-detail-btn" onclick="var u=new URL(window.parent.location.href);u.searchParams.set('unit_modal','{uid_raw}');window.parent.location.assign(u.toString());">Detail &amp; Galeri</button>
              </div>
            </div>
            """
        )
    st.markdown(f'<div class="units-3x2-scroll">{"".join(cards_html)}</div>', unsafe_allow_html=True)

# Panel Galeri Konsumen diperkecil ~50% di bagian bawah dashboard
customer_items = list(data.get("customer_gallery") or data.get("sold_deliveries") or [])
g_cards = []
for item in customer_items:
    p_url = with_cache_buster(resolve_url(source_url, item.get("photo", "")), published_v)
    c_title = html.escape(item.get("title") or "Serah Terima Unit")
    c_sub = html.escape(item.get("buyer") or item.get("date") or "Konsumen Pasar Motor Depok")
    media_html = (
        f'<img src="{html.escape(p_url)}" alt="{c_title}">'
        if p_url
        else '<div class="handover-blank">SLOT SERAH TERIMA</div>'
    )
    g_cards.append(
        f'<div class="handover-card">{media_html}'
        f'<div class="handover-caption"><div class="handover-title">{c_title}</div>'
        f'<div class="handover-sub">{c_sub}</div></div></div>'
    )

if not g_cards:
    for idx in range(8):
        g_cards.append(
            f'<div class="handover-card">'
            f'<div class="handover-blank">KOLASE #{idx + 1}</div>'
            f'<div class="handover-caption"><div class="handover-title">Serah Terima</div>'
            f'<div class="handover-sub">Pasar Motor Depok</div></div></div>'
        )

loop_html = "".join(g_cards) + "".join(g_cards)
st.markdown(
    f"""
    <section class="customer-panel">
      <div class="customer-head">
        <h2>Galeri Konsumen &amp; Serah Terima</h2>
        <span>Geser otomatis tanpa batas · Hover untuk menjeda</span>
      </div>
      <div class="marquee-viewport">
        <div class="marquee-track">
          {loop_html}
        </div>
      </div>
    </section>
    """,
    unsafe_allow_html=True,
)

st.markdown("</div>", unsafe_allow_html=True)
