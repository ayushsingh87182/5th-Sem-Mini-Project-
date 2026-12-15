"""Project AETHER — rebuilt operator interface based on the approved visual references."""
from pathlib import Path
from datetime import datetime
import html
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit.components.v1 as components

from config import settings
from api.client import AetherClient
from utils.topology import topology_svg

ROOT = Path(__file__).parent
st.set_page_config(page_title="PROJECT AETHER | Secure MPLS Operations", page_icon="◢", layout="wide", initial_sidebar_state="expanded")
st.markdown(f"<style>{(ROOT / 'assets' / 'style.css').read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)

client = AetherClient(settings, mock=settings.MOCK_MODE)
PAGES = [
    ("OVERVIEW", [("Dashboard", "▦")]),
   ("NETWORK OPERATIONS", [("Live Telemetry", "⌁"), ("Network Topology", "⌘"), ("Anomaly & Fault Intelligence", "⚠")]),
    ("INTELLIGENCE", [("AETHER Copilot", "◌"), ("Autonomy & Corroborator", "⬡"), ("Attention Heatmap", "▦"), ("Audit Logs", "≡")]),
    ("SYSTEM", [("Settings", "⚙")]),
]
if "aether_page" not in st.session_state: st.session_state.aether_page = "Dashboard"
if "aether_chat" not in st.session_state: st.session_state.aether_chat = []
if "aether_link" not in st.session_state: st.session_state.aether_link = "pe1-p1"


def safe(v, fallback="—"):
    return fallback if v is None or v == "" else v


def fetch_data(method, fallback=None):
    result = method()
    return result.data if result.ok and result.data is not None else (fallback if fallback is not None else {})


def page_heading(eyebrow, title, subtitle):
    st.markdown(f'<div class="eyebrow">{eyebrow}</div><h1 class="page-title">{title}</h1><p class="page-subtitle">{subtitle}</p>', unsafe_allow_html=True)


def get_topology(): return fetch_data(client.topology, {"nodes": [], "links": []})
def get_alerts(): return fetch_data(client.alerts, {"alerts": []}).get("alerts", [])
def get_predictions(): return fetch_data(client.predictions, {"predictions": []}).get("predictions", [])
def get_links():
    data = get_topology()
    return [x.get("id") for x in data.get("links", []) if x.get("id")] or ["pe1-p1"]


def metric_card(icon, label, value, delta="", tone="mint"):
    st.markdown(f'''<div class="metric-card"><div class="metric-icon {tone}">{icon}</div><div class="metric-copy"><div class="metric-label">{label}</div><div class="metric-value">{value}</div><div class="metric-delta">{delta}</div></div></div>''', unsafe_allow_html=True)


def mini_line(values, color="#13b98b", height=92):
    fig = go.Figure(go.Scatter(y=values, mode="lines", line={"color": color, "width": 2.5, "shape": "spline"}, fill="tozeroy", fillcolor="rgba(19,185,139,.10)"))
    fig.update_layout(height=height, margin=dict(l=0,r=0,t=0,b=0), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", xaxis={"visible":False}, yaxis={"visible":False}, showlegend=False)
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar":False})




def render_dashboard():
    alerts = get_alerts()
    preds = get_predictions()
    topology = get_topology()

    critical = sum(
        str(a.get("severity", "")).lower() in ("critical", "high")
        for a in alerts
    )
    risk = max([float(p.get("p15", 0) or 0) for p in preds] or [0])
    count = len(topology.get("links", [])) or 6
    health = max(0, 100 - risk * 100)

    # Dashboard-only styling
    st.markdown("""
    <style>
    .dashboard-kpi-shell {
        background: #ffffff;
        border: 1px solid #e5ebf0;
        border-radius: 18px;
        padding: 18px;
        min-height: 145px;
        box-shadow: 0 5px 18px rgba(20, 42, 65, 0.035);
        box-sizing: border-box;
    }
    .dashboard-kpi-inner {
        background: #ffffff;
        border: 1px solid #e8edf2;
        border-radius: 22px;
        padding: 24px 22px;
        min-height: 105px;
        box-sizing: border-box;
    }
    .dashboard-kpi-label {
        color: #647386;
        font-size: 14px;
        margin-bottom: 8px;
    }
    .dashboard-kpi-value {
        color: #102239;
        font-size: 30px;
        font-weight: 750;
        line-height: 1.1;
    }
    .dashboard-kpi-change {
        margin-top: 10px;
        font-size: 12px;
        font-weight: 650;
    }
    .dashboard-green { color: #13a875; }
    .dashboard-red { color: #e54855; }

    .dashboard-feature {
        background: #ffffff;
        border: 1px solid #e3eaf0;
        border-radius: 19px;
        padding: 24px 22px;
        min-height: 245px;
        box-shadow: 0 5px 18px rgba(20, 42, 65, 0.035);
        box-sizing: border-box;
    }
    .dashboard-feature-title {
        color: #102239;
        font-size: 16px;
        font-weight: 750;
        margin-bottom: 24px;
    }
    .dashboard-util-row {
        display: grid;
        grid-template-columns: 175px minmax(0, 1fr);
        gap: 18px;
        align-items: center;
    }
    .dashboard-util-metric {
        background: #ffffff;
        border: 1px solid #e7edf2;
        border-radius: 19px;
        min-height: 112px;
        padding: 20px;
        display: flex;
        flex-direction: column;
        justify-content: center;
        box-sizing: border-box;
    }
    .dashboard-util-value {
        color: #102239;
        font-size: 34px;
        font-weight: 750;
        line-height: 1.1;
    }
    .dashboard-util-change {
        color: #13a875;
        font-size: 12px;
        font-weight: 650;
        margin-top: 10px;
    }
    .dashboard-util-chart {
        background: #ffffff;
        border: 1px solid #e7edf2;
        border-radius: 19px;
        height: 162px;
        padding: 12px 15px;
        display: flex;
        align-items: center;
        box-sizing: border-box;
    }
    .dashboard-util-chart svg {
        width: 100%;
        height: 125px;
        display: block;
    }
    .dashboard-topology-svg {
        height: 115px;
        display: flex;
        justify-content: center;
        align-items: center;
        overflow: hidden;
        margin-top: 2px;
    }
    .dashboard-topology-svg svg {
        max-height: 115px;
        max-width: 100%;
        width: 100%;
    }
    .dashboard-topology-note {
        text-align: center;
        color: #8995a3;
        font-size: 11px;
        margin-top: 7px;
    }
    .dashboard-shortcut {
        background: #ffffff;
        border: 1px solid #e3eaf0;
        border-radius: 15px;
        min-height: 72px;
        padding: 13px;
        display: flex;
        align-items: center;
        gap: 12px;
        box-sizing: border-box;
    }
    .dashboard-shortcut-icon {
        width: 40px;
        height: 40px;
        flex: 0 0 40px;
        border-radius: 12px;
        background: #e8f8f3;
        color: #079d7e;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 19px;
    }
    .dashboard-shortcut-title {
        color: #14263b;
        font-size: 13px;
        font-weight: 650;
    }
    .dashboard-shortcut-desc {
        color: #8793a1;
        font-size: 10px;
        margin-top: 4px;
    }
    .dashboard-shortcut-arrow {
        margin-left: auto;
        color: #82909d;
        font-size: 17px;
    }
    .dashboard-note {
        color: #8a96a4;
        font-size: 11px;
        margin-top: 22px;
        padding-bottom: 12px;
    }
    </style>
    """, unsafe_allow_html=True)

    # Page heading
    st.markdown(
        '<div class="eyebrow">OVERVIEW / LIVE NETWORK STATUS</div>'
        '<h1 class="page-title">Dashboard</h1>'
        '<p class="page-subtitle">Network overview for secure MPLS operations</p>',
        unsafe_allow_html=True
    )

    # KPI cards
    kpis = [
        ("Network Health", f"{health:.1f}%", "↑ +0.6%", "green"),
        ("Active Alerts", str(len(alerts)),
         f"↑ {critical} high / critical", "red"),
        ("Risk Forecast", f"{risk * 100:.0f}%",
         "↓ 6% · next 15 min", "green"),
        ("MPLS Links", str(count), "● Online", "green")
    ]

    cols = st.columns(4, gap="large")

    for col, (label, value, change, color) in zip(cols, kpis):
        with col:
            st.markdown(
                f"""
                <div class="dashboard-kpi-shell">
                    <div class="dashboard-kpi-inner">
                        <div class="dashboard-kpi-label">{label}</div>
                        <div class="dashboard-kpi-value">{value}</div>
                        <div class="dashboard-kpi-change dashboard-{color}">
                            {change}
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )

    st.markdown("<div style='height:22px'></div>", unsafe_allow_html=True)

    # Network utilization chart
    spark = """
    <svg viewBox="0 0 520 125" preserveAspectRatio="none">
        <defs>
            <linearGradient id="dashboardSparkFill"
                x1="0" x2="0" y1="0" y2="1">
                <stop offset="0" stop-color="#13b98b" stop-opacity=".22"/>
                <stop offset="1" stop-color="#13b98b" stop-opacity=".02"/>
            </linearGradient>
        </defs>
        <path d="M0 78 C28 68 36 74 62 66
        S104 74 130 56 S170 63 196 46
        S232 56 258 40 S300 51 326 30
        S366 42 392 24 S438 32 462 16
        S492 25 520 10 L520 125 L0 125 Z"
        fill="url(#dashboardSparkFill)"/>
        <path d="M0 78 C28 68 36 74 62 66
        S104 74 130 56 S170 63 196 46
        S232 56 258 40 S300 51 326 30
        S366 42 392 24 S438 32 462 16
        S492 25 520 10"
        fill="none" stroke="#13b98b" stroke-width="3.5"
        stroke-linecap="round"/>
    </svg>
    """

    left, right = st.columns([1.38, 0.92], gap="large")

    with left:
        html = f'<div class="dashboard-feature"><div class="dashboard-feature-title">Network Utilization</div><div class="dashboard-util-row"><div class="dashboard-util-metric"><div class="dashboard-util-value">72%</div><div class="dashboard-util-change">↑ +4.2%</div></div><div class="dashboard-util-chart">{spark}</div></div></div>'

        st.markdown(html, unsafe_allow_html=True)

    with right:
        svg = topology_svg(topology, True)

        st.markdown(
            f"""
            <div class="dashboard-feature">
                <div class="dashboard-feature-title">Topology</div>
                <div class="dashboard-topology-svg">
                    {svg}
                </div>
                <div class="dashboard-topology-note">
                    7 network nodes · MPLS core
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

        if st.button(
            "Open topology →",
            key="dash_open_topology",
            use_container_width=False
        ):
            st.session_state.aether_page = "Network Topology"
            st.rerun()

    # Quick access cards
    st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)

    shortcuts = [
    ("Live Telemetry", "Live network metrics", "▥", "Live Telemetry"),
    ("Network Topology", "Network nodes and links", "⌘", "Network Topology"),
    ("Anomaly & Fault Intelligence", "Anomalies and fault predictions", "⚠", "Anomaly & Fault Intelligence"),
    ("Copilot", "AI network assistant", "◌", "AETHER Copilot")
]

    cols = st.columns(4, gap="large")

    for i, (title, desc, icon, target) in enumerate(shortcuts):
        with cols[i]:
            st.markdown(
                f"""
                <div class="dashboard-shortcut">
                    <div class="dashboard-shortcut-icon">{icon}</div>
                    <div>
                        <div class="dashboard-shortcut-title">{title}</div>
                        <div class="dashboard-shortcut-desc">{desc}</div>
                    </div>
                    <div class="dashboard-shortcut-arrow">→</div>
                </div>
                """,
                unsafe_allow_html=True
            )

            if st.button("Open", key=f"shortcut_{i}",
                         use_container_width=True):
                st.session_state.aether_page = target
                st.rerun()

    st.markdown(
        '<div class="dashboard-note">'
        'Select a section from the navigation to explore its complete '
        'operational view.</div>',
        unsafe_allow_html=True
    )



def render_telemetry_page():
    page_heading("NETWORK OPERATIONS  /  TELEMETRY","Live Telemetry","Real-time MPLS link metrics and trends")
    links=get_links(); st.session_state.aether_link=st.selectbox("Network link",links,index=links.index(st.session_state.aether_link) if st.session_state.aether_link in links else 0)
    window=st.selectbox("Time range",["Last 15 minutes","Last 1 hour","Last 6 hours"],index=1)
    minutes={"Last 15 minutes":15,"Last 1 hour":60,"Last 6 hours":360}[window]
    result=client.telemetry_history(st.session_state.aether_link,minutes)
    rows=(result.data or {}).get("points",[]) if result.ok else []
    if not result.ok: st.warning(result.error)
    if not rows: st.info("Waiting for telemetry from the selected link."); return
    latest=rows[-1]
    metrics=[("bandwidth_mbps","Bandwidth","Gbps",1000),("latency_ms","Latency","ms",1),("packet_loss_pct","Packet Loss","%",1),("jitter_ms","Jitter","ms",1)]
    cols=st.columns(4,gap="medium")
    for col,(key,label,unit,divisor) in zip(cols,metrics):
        value=float(latest.get(key,0) or 0)/divisor
        col.markdown(f'<div class="telemetry-kpi"><span>{label}</span><b>{value:.2f} {unit}</b><small>Latest sample</small></div>',unsafe_allow_html=True)
    df=pd.DataFrame(rows); df["timestamp"]=pd.to_datetime(df["timestamp"],errors="coerce")
    fig=make_subplots(rows=2,cols=2,subplot_titles=("Bandwidth utilization","Latency","Packet loss","Jitter"),vertical_spacing=.16,horizontal_spacing=.10)
    specs=[("bandwidth_mbps","#13b98b",1,1,"Mbps"),("latency_ms","#4b86d7",1,2,"ms"),("packet_loss_pct","#e3a23a",2,1,"%"),("jitter_ms","#8c77d8",2,2,"ms")]
    for key,color,r,c,unit in specs:
        if key in df: fig.add_trace(go.Scatter(x=df.timestamp,y=df[key],mode="lines",line={"color":color,"width":2.4,"shape":"spline"},name=key,hovertemplate=f"%{{y:.2f}} {unit}<extra></extra>"),row=r,col=c)
    fig.update_layout(height=520,showlegend=False,margin=dict(l=18,r=18,t=50,b=20),paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",font={"color":"#52627a"})
    fig.update_xaxes(showgrid=False,zeroline=False); fig.update_yaxes(gridcolor="#eaf0f5",zeroline=False)
    st.plotly_chart(fig,use_container_width=True,config={"displayModeBar":False})
    st.caption(f"{st.session_state.aether_link} · {len(rows)} samples · {window} · mock values are simulated locally" )


def render_topology_page():
    page_heading("NETWORK OPERATIONS  /  MPLS MAP","Network Topology","MPLS digital topology and link status")
    data=get_topology(); st.markdown('<div class="legend-row"><span class="legend healthy"></span>Healthy <span class="legend warning"></span>At risk <span class="legend critical"></span>Critical</div>',unsafe_allow_html=True)
    components.html(topology_svg(data), height=600, scrolling=False)
    rows=data.get("links",[])
    if rows:
        df=pd.DataFrame(rows); st.markdown('<div class="section-rule"></div><h3 class="section-title">Link inventory</h3>',unsafe_allow_html=True)
        st.dataframe(df,use_container_width=True,hide_index=True)


def render_alerts_page():
    page_heading("NETWORK OPERATIONS  /  INCIDENTS","Anomaly Alerts","Detected anomalies and events in the network")
    alerts=get_alerts(); critical=[a for a in alerts if str(a.get("severity","")).lower() in ("critical","high")]; warning=[a for a in alerts if str(a.get("severity","")).lower()=="warning"]
    a,b,c=st.columns(3); a.metric("All alerts",len(alerts)); b.metric("Critical / high",len(critical)); c.metric("Warnings",len(warning))
    if not alerts: st.success("No active anomalies detected."); return
    df=pd.DataFrame(alerts); st.dataframe(df,use_container_width=True,hide_index=True)
    if "id" in df:
        selected=st.selectbox("Inspect alert",df["id"].astype(str).tolist())
        detail=client.acp(selected)
        with st.expander("Anomaly Context Packet"): st.json(detail.data if detail.ok else {"error":detail.error})


def render_predictions_page():
    page_heading("NETWORK OPERATIONS  /  FORECASTING","Fault Predictions","AI-based fault risk forecasting for the next 15 and 30 minutes")
    preds=get_predictions(); links=[p.get("link_id") for p in preds if p.get("link_id")]
    if not preds: st.info("No predictions are available yet."); return
    selected=st.selectbox("MPLS link",links or ["pe1-p1"]); item=next((p for p in preds if p.get("link_id")==selected),preds[0])
    a,b,c=st.columns([1,1,1.4],gap="large")
    for col,key,label,color in [(a,"p15","Fault risk · 15 min","#13b98b"),(b,"p30","Fault risk · 30 min","#e2a43a")]:
        v=max(0,min(1,float(item.get(key,0) or 0)))*100
        fig=go.Figure(go.Indicator(mode="gauge+number",value=v,number={"suffix":"%","font":{"size":30,"color":"#15243a"}},gauge={"axis":{"range":[0,100],"tickcolor":"#8c9aad"},"bar":{"color":color},"bgcolor":"#f3f7fa","borderwidth":0,"steps":[{"range":[0,40],"color":"#e2f6ef"},{"range":[40,75],"color":"#fff2d9"},{"range":[75,100],"color":"#fde6e9"}]},title={"text":label,"font":{"size":13,"color":"#5e6d82"}}))
        fig.update_layout(height=225,margin=dict(l=18,r=18,t=42,b=0),paper_bgcolor="rgba(0,0,0,0)")
        col.plotly_chart(fig,use_container_width=True,config={"displayModeBar":False})
    with c:
        st.markdown('<div class="prediction-detail"><div class="detail-label">Predicted fault class</div><b>'+html.escape(str(item.get("fault_class","Unknown")).replace("_"," ").upper())+'</b><div class="detail-label">Confidence</div><b>'+f'{float(item.get("confidence",0) or 0)*100:.0f}%'+'</b><div class="detail-label">Time to failure</div><b>'+html.escape(str(item.get("ttf_seconds","—")))+' sec</b><div class="detail-label">Anomaly score</div><b>'+f'{float(item.get("anomaly_score",0) or 0):.2f}'+'</b></div>',unsafe_allow_html=True)
    st.markdown('<div class="section-rule"></div><h3 class="section-title">Risk by link</h3>',unsafe_allow_html=True)
    st.dataframe(pd.DataFrame(preds),use_container_width=True,hide_index=True)

def render_anomaly_fault_page():
    page_heading(
        "NETWORK OPERATIONS / INTELLIGENCE",
        "Anomaly & Fault Intelligence",
        "Network anomaly detection and predictive fault monitoring"
    )

    # SECTION 1: ANOMALY DETECTION
    st.markdown(
        '<h3 class="section-title">Anomaly Detection</h3>',
        unsafe_allow_html=True
    )

    alerts = get_alerts()

    critical = [
        a for a in alerts
        if str(a.get("severity", "")).lower() in ("critical", "high")
    ]
    warning = [
        a for a in alerts
        if str(a.get("severity", "")).lower() == "warning"
    ]

    a, b, c = st.columns(3)
    a.metric("All alerts", len(alerts))
    b.metric("Critical / high", len(critical))
    c.metric("Warnings", len(warning))

    if alerts:
        df = pd.DataFrame(alerts)
        st.dataframe(df, use_container_width=True, hide_index=True)

        if "id" in df.columns:
            selected = st.selectbox(
                "Inspect alert",
                df["id"].astype(str).tolist(),
                key="combined_alert_select"
            )
            detail = client.acp(selected)

            with st.expander("Anomaly Context Packet"):
                st.json(
                    detail.data if detail.ok
                    else {"error": detail.error}
                )
    else:
        st.success("No active anomalies detected.")

    # SECTION 2: FAULT PREDICTION
    st.markdown(
        '<div class="section-rule"></div>'
        '<h3 class="section-title">Fault Prediction</h3>'
        '<p class="muted-small">AI-based fault risk forecasting for the next 15 and 30 minutes.</p>',
        unsafe_allow_html=True
    )

    preds = get_predictions()
    links = [
        p.get("link_id")
        for p in preds
        if p.get("link_id")
    ]

    if not preds:
        st.info("No predictions are available yet.")
    else:
        selected_link = st.selectbox(
            "Select MPLS link",
            links or ["pe1-p1"],
            key="combined_prediction_link"
        )

        item = next(
            (p for p in preds if p.get("link_id") == selected_link),
            preds[0]
        )

        a, b, c = st.columns([1, 1, 1.4], gap="large")

        for col, key, label, color in [
            (a, "p15", "Fault risk · 15 min", "#13b98b"),
            (b, "p30", "Fault risk · 30 min", "#e2a43a")
        ]:
            v = max(0, min(1, float(item.get(key, 0) or 0))) * 100

            fig = go.Figure(
                go.Indicator(
                    mode="gauge+number",
                    value=v,
                    number={
                        "suffix": "%",
                        "font": {"size": 30, "color": "#15243a"}
                    },
                    gauge={
                        "axis": {
                            "range": [0, 100],
                            "tickcolor": "#8c9aad"
                        },
                        "bar": {"color": color},
                        "bgcolor": "#f3f7fa",
                        "borderwidth": 0,
                        "steps": [
                            {"range": [0, 40], "color": "#e2f6ef"},
                            {"range": [40, 75], "color": "#fff2d9"},
                            {"range": [75, 100], "color": "#fde6e9"}
                        ]
                    },
                    title={
                        "text": label,
                        "font": {"size": 13, "color": "#5e6d82"}
                    }
                )
            )

            fig.update_layout(
                height=225,
                margin=dict(l=18, r=18, t=42, b=0),
                paper_bgcolor="rgba(0,0,0,0)"
            )

            col.plotly_chart(
                fig,
                use_container_width=True,
                config={"displayModeBar": False}
            )

        with c:
            st.markdown(
                '<div class="prediction-detail">'
                '<div class="detail-label">Predicted fault class</div>'
                '<b>' + html.escape(
                    str(item.get("fault_class", "Unknown"))
                    .replace("_", " ").upper()
                ) + '</b>'
                '<div class="detail-label">Confidence</div>'
                '<b>' + f'{float(item.get("confidence", 0) or 0) * 100:.0f}%' + '</b>'
                '<div class="detail-label">Time to failure</div>'
                '<b>' + html.escape(str(item.get("ttf_seconds", "—"))) + ' sec</b>'
                '<div class="detail-label">Anomaly score</div>'
                '<b>' + f'{float(item.get("anomaly_score", 0) or 0):.2f}' + '</b>'
                '</div>',
                unsafe_allow_html=True
            )

        st.markdown(
            '<div class="section-rule"></div>'
            '<h3 class="section-title">Risk by Link</h3>',
            unsafe_allow_html=True
        )

        st.dataframe(
            pd.DataFrame(preds),
            use_container_width=True,
            hide_index=True
        )



def render_copilot_page():
    page_heading("INTELLIGENCE  /  LOCAL ASSISTANT","AETHER Copilot","Your offline network intelligence assistant")
    tools_col, chat_col = st.columns([1,3.4],gap="large")
    with tools_col:
        st.markdown('<div class="copilot-side-title">SUGGESTED PROMPTS</div>',unsafe_allow_html=True)
        prompts=["What's the current network health?","Explain the most important active anomaly.","Which link has the highest fault risk?","What should the operator investigate next?"]
        for i,prompt in enumerate(prompts):
            if st.button(prompt,key=f"prompt_{i}",use_container_width=True):
                st.session_state.aether_pending=prompt
        st.markdown('<div class="copilot-side-note">LOCAL INFERENCE<br/>Answers are generated by the configured local backend. Verify evidence before operational action.</div>',unsafe_allow_html=True)
    with chat_col:
        top1,top2=st.columns([5,1])
        top1.markdown('<div class="chat-title">Conversation</div><div class="muted-small">Ask about telemetry, anomalies, predictions or recommendations.</div>',unsafe_allow_html=True)
        if top2.button("＋ New chat",use_container_width=True): st.session_state.aether_chat=[]; st.rerun()
        st.markdown('<div class="chat-divider"></div>',unsafe_allow_html=True)
        history=st.session_state.aether_chat
        if not history:
            st.markdown('<div class="chat-empty"><div class="chat-emblem">A</div><h3>How can I help with your network?</h3><p>Ask a question to begin. AETHER uses the local network context available to the backend.</p></div>',unsafe_allow_html=True)
        for msg in history:
            with st.chat_message(msg["role"]): st.markdown(msg["content"])
        question=st.chat_input("Message AETHER Copilot…",key="aether_chat_input")
        if not question: question=st.session_state.pop("aether_pending",None)
        if question:
            st.session_state.aether_chat.append({"role":"user","content":question})
            with st.spinner("Consulting local inference…"):
                result=client.query(question)
            if result.ok:
                data=result.data or {}; answer=data.get("answer","No answer returned.")
                st.session_state.aether_chat.append({"role":"assistant","content":answer})
            else: st.session_state.aether_chat.append({"role":"assistant","content":result.error or "Local assistant unavailable."})
            st.rerun()


def render_autonomy_page():
    page_heading("INTELLIGENCE  /  SAFETY CONTROLS","Autonomy & Corroborator","Recommendations, confidence and multi-signal safety validation")
    state=fetch_data(client.autonomy_state,{"mode":"RECOMMEND_ONLY","corroborator_verdict":"UNKNOWN","safety_trip":False})
    mode=state.get("mode","RECOMMEND_ONLY"); verdict=state.get("corroborator_verdict","UNKNOWN"); trip=state.get("safety_trip",False)
    a,b,c=st.columns(3); a.metric("Autonomy mode",mode); b.metric("Corroborator",verdict); c.metric("Safety trip","ACTIVE" if trip else "Clear")
    st.markdown(f'<div class="status-explanation"><b>{"Safety trip active" if trip else "Corroborator status"}</b><p>{html.escape(str(state.get("reason","No additional explanation returned.")))}</p></div>',unsafe_allow_html=True)
    selected=st.selectbox("Operating mode",["RECOMMEND_ONLY","AUTO_EXECUTE"],index=0 if mode=="RECOMMEND_ONLY" else 1)
    if st.button("Apply operating mode"):
        res=client.set_mode(selected); st.success("Mode updated") if res.ok else st.error(res.error)
    recs=fetch_data(client.recommendations,{"recommendations":[]}).get("recommendations",[])
    st.markdown('<div class="section-rule"></div><h3 class="section-title">Pending recommendations</h3>',unsafe_allow_html=True)
    if recs:
        for rec in recs:
            rid=rec.get("id","unknown"); st.write(rec.get("action","Recommended network action"),"·",rec.get("confidence",""))
            x,y=st.columns([1,1])
            if x.button("Approve",key=f"approve_{rid}"): client.recommendation_decision(rid,"approve"); st.rerun()
            if y.button("Reject",key=f"reject_{rid}"): client.recommendation_decision(rid,"reject"); st.rerun()
    else: st.info("No pending recommendations.")


def render_heatmap_page():
    page_heading("INTELLIGENCE  /  MODEL EXPLAINABILITY","Attention Heatmap","Inspect which telemetry signals influence the model")
    link=st.selectbox("MPLS link",get_links()); res=client.attention(link)
    if not res.ok: st.warning(res.error); return
    data=res.data or {}; matrix=data.get("matrix",[]); features=data.get("features",["Bandwidth","Latency","Packet loss","Jitter"])
    if not matrix: st.info("No attention data available."); return
    fig=go.Figure(go.Heatmap(z=matrix,x=features,y=[f"Window {i+1}" for i in range(len(matrix))],colorscale=[[0,"#e7f7f2"],[.5,"#64cdb0"],[1,"#087e70"]],zmin=0,zmax=1,colorbar={"title":"Weight"}))
    fig.update_layout(height=440,margin=dict(l=10,r=10,t=20,b=20),paper_bgcolor="rgba(0,0,0,0)",font={"color":"#52627a"})
    st.plotly_chart(fig,use_container_width=True,config={"displayModeBar":False})


def render_audit_page():
    page_heading("INTELLIGENCE  /  AUDIT TRAIL","Audit Logs","Operator actions and system events")
    data=fetch_data(client.audit,{"entries":[]}); rows=data.get("entries",[])
    if not rows: st.info("No audit events returned."); return
    st.dataframe(pd.DataFrame(rows),use_container_width=True,hide_index=True)
    verified=sum(bool(r.get("verified")) for r in rows); st.caption(f"Signature verification: {verified}/{len(rows)} entries verified. Demo signatures are placeholders, not cryptographic proof.")


def render_settings_page():
    page_heading("SYSTEM  /  CONFIGURATION","Settings","Local runtime configuration and connection status")
    health=client.health(); st.metric("Backend status","Online" if health.ok else "Offline")
    st.write("**API endpoint:**",settings.API_URL); st.write("**Mode:**","Local mock data" if settings.MOCK_MODE else "Connected backend")
    st.write("**Refresh interval:**",f"{settings.REFRESH_SECONDS} seconds")
    st.info("The interface uses bundled local assets. A localhost backend indicator alone does not prove that the host is fully air-gapped.")
    if settings.MOCK_MODE:
        st.markdown('<div class="section-rule"></div><h3 class="section-title">Demo controls</h3>',unsafe_allow_html=True)
        links=get_links(); link=st.selectbox("Target link",links); fault=st.selectbox("Fault scenario",["latency_spike","packet_loss","congestion","jitter_storm","link_flap","device_failure"])
        x,y=st.columns(2)
        if x.button("Inject fault",type="primary"): client.inject_fault(fault,link); st.success("Local demo fault injected.")
        if y.button("Clear fault"): client.clear_fault(); st.success("Demo fault cleared.")

# Sidebar: one continuous dark navigation rail, no white card inside it.
with st.sidebar:
    st.markdown('''<div class="brand-lockup"><div class="brand-mark"><span>A</span></div><div class="brand-wordmark"><b>PROJECT</b><strong>AETHER</strong></div></div><div class="brand-tagline">Air-Gapped Predictive Copilot<br/>for Secure MPLS Operations</div><div class="sidebar-divider"></div>''',unsafe_allow_html=True)
    for group,items in PAGES:
        st.markdown(f'<div class="nav-group">{group}</div>',unsafe_allow_html=True)
        for label,icon in items:
            active=st.session_state.aether_page==label
            if st.button(f"{icon}   {label}",key=f"nav_{label}",use_container_width=True,type="primary" if active else "secondary"):
                st.session_state.aether_page=label; st.rerun()
    st.markdown('<div class="sidebar-bottom"><span class="online-dot"></span>'+('SIMULATION ENVIRONMENT' if settings.MOCK_MODE else 'LOCAL API CONNECTION')+'</div>',unsafe_allow_html=True)

# Thin utility strip across the top, matching the reference screens.
health=client.health(); online=health.ok
u1, u2, u3 = st.columns([5, 2, 1], gap="medium")
with u1: st.markdown('<div class="top-project">PROJECT AETHER <span>· AIR-GAPPED PREDICTIVE COPILOT</span></div>',unsafe_allow_html=True)
with u2: st.markdown(f'<div class="top-status"><i class="status-dot {"up" if online else "down"}"></i>{"ONLINE" if online else "OFFLINE"} · LOCAL</div>',unsafe_allow_html=True)
with u3: st.markdown(
    f'<div class="top-time">{datetime.now().strftime("%H:%M")}</div>',
    unsafe_allow_html=True
)
st.markdown('<div class="top-rule"></div>',unsafe_allow_html=True)

page=st.session_state.aether_page
if page=="Dashboard": render_dashboard()
elif page=="Live Telemetry": render_telemetry_page()
elif page=="Network Topology": render_topology_page()
elif page=="Anomaly & Fault Intelligence":
    render_anomaly_fault_page()
elif page=="AETHER Copilot": render_copilot_page()
elif page=="Autonomy & Corroborator": render_autonomy_page()
elif page=="Attention Heatmap": render_heatmap_page()
elif page=="Audit Logs": render_audit_page()
elif page=="Settings": render_settings_page()

st.markdown('<div class="app-footer">PROJECT AETHER  ·  Secure MPLS operations console  ·  Operator approval remains required for production actions.</div>',unsafe_allow_html=True)
