import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np

# 1. Input Data - Flexible and dynamic
data = {
    'Year': ['2021', '2022', '2023', '2024'],
    'Publications': [100, 1200, 150, 150]
}
df = pd.DataFrame(data)

# 2. Dynamic MBS Calculation: (Current / Historical Min)
# We calculate it for each year, relative to the minimum seen so far
baseline = df['Publications'].min()
df['MBS'] = df['Publications'] / baseline

# 3. Anomaly Detection: Detect the primary 'Shock' (MBS > 6 is current threshold)
THRESHOLD = 6.0
df['Status'] = np.where(df['MBS'] > THRESHOLD, 'Shock', 'Normal')
colors = ['#e74c3c' if s == 'Shock' else '#2ecc71' for s in df['Status']]

# Create text for MBS only where it's significant (e.g., above 3 or max)
max_mbs_val = df['MBS'].max()
max_idx = df['MBS'].idxmax()
mbs_labels = ['' for _ in range(len(df))]
mbs_labels[max_idx] = f"🚨 MBS = {max_mbs_val:.1f}"

# 4. Create the Figure with Dual Axis
fig = make_subplots(specs=[[{"secondary_y": True}]])

# Add Publication Bars
fig.add_trace(
    go.Bar(
        x=df['Year'],
        y=df['Publications'],
        name="عدد النشرات (Publications)",
        marker=dict(
            color=colors,
            line=dict(color='#2c3e50', width=1.5)
        ),
        opacity=0.85,
        hovertemplate="<b>السنة:</b> %{x}<br><b>النشرات:</b> %{y}<extra></extra>"
    ),
    secondary_y=False,
)

# Add MBS Metric (Scatter + Text)
fig.add_trace(
    go.Scatter(
        x=df['Year'],
        y=df['MBS'],
        name="مؤشر (MBS Indicator)",
        mode='lines+markers+text',
        marker=dict(
            size=18, 
            color='#f1c40f', 
            symbol='star',
            line=dict(color='#000', width=1)
        ),
        line=dict(width=4, color='#f1c40f', dash='dot'),
        text=mbs_labels,
        textposition="top center",
        textfont=dict(color="#e74c3c", size=16, family="Arial Black"),
        hovertemplate="<b>قيمة MBS:</b> %{y:.2f}<extra></extra>"
    ),
    secondary_y=True,
)

# 5. Add Reference Danger Line
fig.add_hline(
    y=THRESHOLD, 
    line_dash="dash", 
    line_color="#c0392b", 
    line_width=3,
    annotation_text="🔥 خط الخطر (Critical Risk > 6)", 
    annotation_position="bottom right",
    annotation_font=dict(color="#c0392b", size=12),
    secondary_y=True
)

# 6. Premium Layout Configuration
fig.update_layout(
    title=dict(
        text="<b>Min-Based Shock Ratio (MBS) Intelligence</b><br><span style='font-size:14px;color:#7f8c8d'>Dynamic Risk Detection Framework for Journal Audits</span>",
        x=0.5,
        font=dict(size=24, family="Outfit, Arial, sans-serif")
    ),
    template="plotly_white",
    hovermode="x unified",
    showlegend=True,
    legend=dict(
        orientation="h", 
        yanchor="bottom", 
        y=1.05, 
        xanchor="center", 
        x=0.5,
        bgcolor='rgba(255,255,255,0.8)',
        bordercolor='lightgrey',
        borderwidth=1
    ),
    margin=dict(l=60, r=60, t=120, b=60),
    plot_bgcolor='rgba(248, 249, 250, 0.5)',
)

# 7. Axis Styling
fig.update_yaxes(
    title_text="<b>إجمالي النشرات (Publications)</b>", 
    secondary_y=False, 
    showgrid=True, 
    gridcolor='rgba(0,0,0,0.05)',
    zeroline=True,
    zerolinecolor='grey'
)
fig.update_yaxes(
    title_text="<b>قيمة مؤشر (MBS)</b>", 
    secondary_y=True, 
    range=[0, max(20, max_mbs_val + 5)], 
    showgrid=False
)
fig.update_xaxes(
    title_text="<b>السنوات (Years)</b>",
    showline=True,
    linewidth=2,
    linecolor='black'
)

# 8. Show the Visualization
fig.show()
