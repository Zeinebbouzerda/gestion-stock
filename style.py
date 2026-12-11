"""Styles dynamiques de StockPilot : thèmes clair/sombre et luminosité."""

def _mix(hex_color, target, amount):
    a = amount
    src = tuple(int(hex_color[i:i+2], 16) for i in (1, 3, 5))
    dst = tuple(int(target[i:i+2], 16) for i in (1, 3, 5))
    rgb = tuple(round(x * (1-a) + y*a) for x, y in zip(src, dst))
    return "#" + "".join(f"{v:02X}" for v in rgb)


def build_css(theme="Clair", brightness=100):
    """Construit le CSS selon le thème et le niveau de luminosité (70 à 120 %)."""
    dark = theme == "Sombre"
    level = max(70, min(120, int(brightness)))
    if dark:
        bg = _mix("#111827", "#000000", (100-level)/100 if level < 100 else 0)
        card = "#1F2937"
        text = "#F8FAFC"
        muted = "#A8B3C5"
        border = "#374151"
        input_bg = "#111827"
    else:
        bg = _mix("#F3F4FA", "#FFFFFF", max(0, (level-100)/100))
        if level < 100:
            bg = _mix("#F3F4FA", "#CBD5E1", (100-level)/100)
        card = "#FFFFFF"
        text = "#111827"
        muted = "#64748B"
        border = "#E2E8F0"
        input_bg = "#FFFFFF"

    return f"""
    <style>
    :root {{
      --app-bg: {bg}; --card-bg: {card}; --main-text: {text};
      --muted-text: {muted}; --line-color: {border}; --input-bg: {input_bg};
    }}
    #MainMenu, footer {{visibility: hidden;}}
    .stApp {{background: var(--app-bg); color: var(--main-text);}}
    .block-container {{padding-top: 1.8rem; padding-bottom: 3rem; max-width: 1450px;}}
    [data-testid="stHeader"] {{background: transparent;}}
    .hero {{
      background: linear-gradient(120deg, #4F46E5 0%, #06B6D4 100%);
      color: white; padding: 1.5rem 1.9rem; border-radius: 20px;
      margin: 0 0 2rem 0; box-shadow: 0 10px 30px rgba(79,70,229,.20);
    }}
    .hero h1 {{color:white; margin:0; font-size:1.9rem; padding:0;}}
    .hero p {{margin:.35rem 0 0 0; opacity:.92;}}
    .kpi {{background:var(--card-bg); color:var(--main-text); border-radius:16px;
      padding:1rem 1.2rem; border:1px solid var(--line-color);
      box-shadow:0 2px 10px rgba(15,23,42,.05); height:100%;}}
    .kpi .label {{font-size:.8rem; color:var(--muted-text); text-transform:uppercase;
      letter-spacing:.05em; font-weight:600;}}
    .kpi .value {{font-size:1.7rem; font-weight:700; color:var(--main-text); margin:.15rem 0;}}
    .kpi .delta {{font-size:.85rem; font-weight:600;}}
    .up {{color:#10B981;}} .down {{color:#EF4444;}} .neutral {{color:var(--muted-text);}}
    .chart-card {{background:var(--card-bg); border-radius:16px; padding:.5rem .8rem;
      border:1px solid var(--line-color); box-shadow:0 2px 10px rgba(15,23,42,.04);
      margin:1rem 0;}}
    section[data-testid="stSidebar"] {{background:var(--card-bg); border-right:1px solid var(--line-color);}}
    div[data-testid="stForm"] {{background:var(--card-bg); border-radius:16px; border:1px solid var(--line-color); padding:1rem;}}
    div[data-baseweb="select"] > div, div[data-baseweb="input"] > div,
    div[data-baseweb="textarea"] > div {{background:var(--input-bg);}}
    h1,h2,h3,h4,p,label {{color:var(--main-text);}}
    .settings-card {{background:var(--card-bg); border:1px solid var(--line-color);
      border-radius:16px; padding:1.2rem; margin:.5rem 0 1rem 0;}}
    </style>
    """

# Compatibilité avec l'ancien import éventuel.
CSS = build_css()


def kpi(label, value, delta=None, inverse=False):
    if delta is None:
        d = '<span class="delta neutral">&nbsp;</span>'
    else:
        bon = (delta >= 0) != inverse
        d = f'<span class="delta {"up" if bon else "down"}">{"▲" if delta >= 0 else "▼"} {abs(delta):.1f} % vs période préc.</span>'
    return f'<div class="kpi"><div class="label">{label}</div><div class="value">{value}</div>{d}</div>'


def kpi_simple(label, value, note="", cls="neutral"):
    return (f'<div class="kpi"><div class="label">{label}</div><div class="value">{value}</div>'
            f'<span class="delta {cls}">{note or "&nbsp;"}</span></div>')
