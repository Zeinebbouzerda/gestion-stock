CSS = """
<style>
#MainMenu, footer {visibility: hidden;}
.block-container {padding-top: 1.5rem; padding-bottom: 3rem; max-width: 1300px;}
.hero {background: linear-gradient(120deg, #4F46E5 0%, #06B6D4 100%); color: white; padding: 1.4rem 1.8rem;
       border-radius: 18px; margin-bottom: 1.2rem; box-shadow: 0 10px 30px rgba(79,70,229,.25);}
.hero h1 {color: white; margin: 0; font-size: 1.8rem; padding: 0;}
.hero p {margin: .2rem 0 0 0; opacity: .9;}
.kpi {background: white; border-radius: 16px; padding: 1rem 1.2rem; border: 1px solid #E8ECF4;
      box-shadow: 0 2px 10px rgba(15,23,42,.04); height: 100%;}
.kpi .label {font-size: .8rem; color: #64748B; text-transform: uppercase; letter-spacing: .05em; font-weight: 600;}
.kpi .value {font-size: 1.7rem; font-weight: 700; color: #0F172A; margin: .15rem 0;}
.kpi .delta {font-size: .85rem; font-weight: 600;}
.up {color: #10B981;} .down {color: #EF4444;} .neutral {color: #64748B;}
.chart-card {background: white; border-radius: 16px; padding: .5rem .8rem; border: 1px solid #E8ECF4;
             box-shadow: 0 2px 10px rgba(15,23,42,.04); margin-bottom: 1rem;}
.badge {display:inline-block; padding: .15rem .6rem; border-radius: 999px; font-size: .78rem; font-weight: 600;}
.badge-red {background:#FEE2E2; color:#B91C1C;} .badge-green {background:#D1FAE5; color:#047857;}
section[data-testid="stSidebar"] {background: #FFFFFF; border-right: 1px solid #E8ECF4;}
div[data-testid="stForm"] {background: white; border-radius: 16px; border: 1px solid #E8ECF4;}
</style>
"""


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
