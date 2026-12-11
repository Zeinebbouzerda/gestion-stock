
"""Styles et composants visuels de StockPilot."""


def build_css(
    theme="Clair",
    brightness=100,
    contrast=100,
    font_size="Moyenne",
    density="Confortable",
    accent="#4F46E5"
):
    dark = theme == "Sombre"

    bg = "#0B1220" if dark else "#F4F6FB"
    surface = "#111C2E" if dark else "#FFFFFF"
    text = "#E5EAF3" if dark else "#0F172A"
    muted = "#A7B2C5" if dark else "#64748B"
    border = "#26354B" if dark else "#E8ECF4"

    shadow = (
        "0 8px 24px rgba(0,0,0,.18)"
        if dark else "0 4px 18px rgba(15,23,42,.05)"
    )

    font = {
        "Petite": "14px",
        "Moyenne": "16px",
        "Grande": "18px"
    }.get(font_size, "16px")

    pad = "0.7rem" if density == "Compacte" else "1rem"

    return f"""
    <style>
    :root {{
        --sp-bg: {bg};
        --sp-surface: {surface};
        --sp-text: {text};
        --sp-muted: {muted};
        --sp-border: {border};
        --sp-accent: {accent};
        --sp-brightness: {brightness / 100:.2f};
        --sp-contrast: {contrast / 100:.2f};
    }}

    html, body, [data-testid="stAppViewContainer"] {{
        background: var(--sp-bg);
        color: var(--sp-text);
        font-size: {font};
    }}

    [data-testid="stHeader"] {{
        background: transparent;
    }}

    #MainMenu, footer {{
        visibility: hidden;
    }}

    .block-container {{
        padding-top: 1.5rem;
        padding-bottom: 3rem;
        max-width: 1450px;
    }}

    [data-testid="stSidebar"] {{
        background: var(--sp-surface);
        border-right: 1px solid var(--sp-border);
    }}

    [data-testid="stSidebar"] * {{
        color: var(--sp-text);
    }}

    .hero {{
        background: linear-gradient(
            120deg, {accent} 0%, #06B6D4 100%
        );
        color: white;
        padding: 1.4rem 1.8rem;
        border-radius: 18px;
        margin-bottom: 1.2rem;
        box-shadow: 0 10px 30px {accent}35;
    }}

    .hero h1 {{
        color: white;
        margin: 0;
        font-size: 1.8rem;
        padding: 0;
    }}

    .hero p {{
        margin: .2rem 0 0;
        opacity: .92;
    }}

    .kpi {{
        background: var(--sp-surface);
        color: var(--sp-text);
        border-radius: 16px;
        padding: {pad} 1.2rem;
        border: 1px solid var(--sp-border);
        box-shadow: {shadow};
        height: 100%;
    }}

    .kpi .label {{
        font-size: .8rem;
        color: var(--sp-muted);
        text-transform: uppercase;
        letter-spacing: .05em;
        font-weight: 600;
    }}

    .kpi .value {{
        font-size: 1.7rem;
        font-weight: 750;
        color: var(--sp-text);
        margin: .15rem 0;
    }}

    .kpi .delta {{
        font-size: .85rem;
        font-weight: 600;
    }}

    .up {{ color: #10B981; }}
    .down {{ color: #EF4444; }}
    .neutral {{ color: var(--sp-muted); }}

    .chart-card {{
        background: var(--sp-surface);
        border-radius: 16px;
        padding: .5rem .8rem;
        border: 1px solid var(--sp-border);
        box-shadow: {shadow};
        margin-bottom: 1rem;
    }}

    .badge {{
        display: inline-block;
        padding: .15rem .6rem;
        border-radius: 999px;
        font-size: .78rem;
        font-weight: 600;
    }}

    .badge-red {{
        background: #FEE2E2;
        color: #B91C1C;
    }}

    .badge-green {{
        background: #D1FAE5;
        color: #047857;
    }}

    div[data-testid="stForm"] {{
        background: var(--sp-surface);
        border-radius: 16px;
        border: 1px solid var(--sp-border);
        padding: .8rem;
    }}

    [data-testid="stDataFrame"],
    [data-testid="stTable"] {{
        border: 1px solid var(--sp-border);
        border-radius: 12px;
    }}

    [data-testid="stMetric"] {{
        background: var(--sp-surface);
        border: 1px solid var(--sp-border);
        padding: 1rem;
        border-radius: 14px;
    }}

    [data-testid="stMarkdownContainer"] p,
    label,
    [data-testid="stWidgetLabel"] {{
        color: var(--sp-text);
    }}

    [data-baseweb="select"] > div,
    [data-baseweb="input"] > div,
    [data-baseweb="textarea"] > div {{
        background: var(--sp-surface);
        border-color: var(--sp-border);
    }}

    button[kind="primary"] {{
        background: var(--sp-accent);
        border-color: var(--sp-accent);
    }}

    [data-testid="stAppViewContainer"] {{
        filter: brightness(var(--sp-brightness))
                contrast(var(--sp-contrast));
    }}

    @media (max-width: 900px) {{
        .block-container {{
            padding-left: 1rem;
            padding-right: 1rem;
        }}

        .hero {{
            padding: 1.1rem;
        }}
    }}
    </style>
    """
def kpi(label, value, delta=None, inverse=False):
    if delta is None:
        d = '<span class="delta neutral">&nbsp;</span>'
    else:
        bon = (delta >= 0) != inverse
        d = (
            f'<span class="delta {"up" if bon else "down"}">'
            f'{"▲" if delta >= 0 else "▼"} '
            f'{abs(delta):.1f} % vs période préc.</span>'
        )

    return (
        f'<div class="kpi">'
        f'<div class="label">{label}</div>'
        f'<div class="value">{value}</div>'
        f'{d}</div>'
    )


def kpi_simple(label, value, note="", cls="neutral"):
    return (
        f'<div class="kpi">'
        f'<div class="label">{label}</div>'
        f'<div class="value">{value}</div>'
        f'<span class="delta {cls}">{note or "&nbsp;"}</span>'
        f'</div>'
    )