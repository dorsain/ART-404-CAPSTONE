import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from pathlib import Path

st.set_page_config(page_title='Around the World in 48 Drives', page_icon='🌍', layout='wide')
st.markdown('''<style>.stApp{background:#101b2b;color:#f5f0e8}.block-container{padding-top:2rem}.hero{background:linear-gradient(110deg,#19344a,#26364c);border:1px solid #43586b;border-radius:18px;padding:22px 28px;margin-bottom:16px}.hero h1{color:#f9d895;margin:0;font-size:2.6rem}.hero p{color:#d3e2e5;margin:6px 0}.stMetric{background:#1b2d40;border-radius:14px;padding:12px}</style>''', unsafe_allow_html=True)
BASE = Path(__file__).parent
@st.cache_data
def load():
    d = pd.read_csv(BASE/'driving_log.csv', encoding='utf-8-sig')
    m = pd.read_csv(BASE/'music_allocations.csv')
    d['Date'] = pd.to_datetime(d['Date'], format='%d %b %Y')
    m['Date'] = pd.to_datetime(m['Date'], format='%d %b %Y')
    for c in ['Morning top speed','Afternoon top speed']:
        d[c+' mph'] = pd.to_numeric(d[c].astype(str).str.extract(r'(\d+(?:\.\d+)?)')[0], errors='coerce')
    return d.sort_values('Date'),m

df,music = load()
country_iso={'USA':'USA','South Africa':'ZAF','France':'FRA','Haiti':'HTI','Japan':'JPN','DR Congo':'COD','Dominican Republic':'DOM','Jamaica':'JAM','Brazil':'BRA','China':'CHN','Nigeria':'NGA'}
# Regional/unspecified listening cannot be assigned to one country; show in totals but not map.

st.markdown('<div class="hero"><h1>🌍 Around the World in 48 Drives</h1><p>One commute. Many soundtracks. A virtual passport powered by music.</p></div>',unsafe_allow_html=True)
st.caption('Creative data-art project · Sep 18 – Dec 11, 2026 · 48 Monday–Thursday dates (Sep 21 – Dec 10) · Additional observations are simulated')
with st.sidebar:
    st.header('🎛️ Your journey')
    period = st.date_input('Select date range', value=(df.Date.min().date(),df.Date.max().date()),min_value=df.Date.min().date(),max_value=df.Date.max().date())
    if isinstance(period,tuple) and len(period)==2:
        start,end=pd.Timestamp(period[0]),pd.Timestamp(period[1])
    else:
        start,end=df.Date.min(),df.Date.max()
    travel_scale=st.select_slider('Virtual travel: each listening minute equals…',options=[1,60,1440],value=60,format_func=lambda x:{1:'1 virtual minute',60:'1 virtual hour',1440:'1 virtual day'}[x])
    st.markdown('**Important:** Music minutes are estimated by equally splitting each commute among the listed origins, assuming music played for the full drive. Return-trip listening is assumed to match the morning mix.')
    st.markdown('**Map limitation:** “Caribbean (regional)” and “Other / unspecified” have no single country and appear in rankings, not the map.')

view=df[df.Date.between(start,end)].copy()
plays=music[music.Date.between(start,end)].copy()
summary=plays.groupby('Country / region',as_index=False)['Estimated listening minutes'].sum().sort_values('Estimated listening minutes',ascending=False)
summary['Virtual hours']=summary['Estimated listening minutes']*travel_scale/60
summary['Virtual days']=summary['Virtual hours']/24
summary['Share %']=summary['Estimated listening minutes']/max(summary['Estimated listening minutes'].sum(),1)*100

c1,c2,c3,c4=st.columns(4)
c1.metric('Commute days',len(view))
c2.metric('Avg morning commute',f'{view["Commute (minutes)"].mean():.1f} min' if len(view) else '—')
c3.metric('Estimated music time',f'{plays["Estimated listening minutes"].sum():,.0f} min')
c4.metric('Virtual travel',f'{summary["Virtual days"].sum():,.1f} days')

st.subheader('🗺️ Your musical world tour')
mapdata=summary.assign(iso=summary['Country / region'].map(country_iso)).dropna(subset=['iso'])
fig=px.choropleth(mapdata,locations='iso',color='Estimated listening minutes',hover_name='Country / region',
    hover_data={'Estimated listening minutes':':.1f','Virtual days':':.2f','Share %':':.1f','iso':False},
    color_continuous_scale=['#4a7387','#57b8a5','#f3c96e','#ed8768'],projection='natural earth')
fig.update_geos(showframe=False,showcoastlines=True,coastlinecolor='#5d7384',showland=True,landcolor='#23364b',showocean=True,oceancolor='#13283c',bgcolor='#101b2b')
fig.update_layout(height=470,paper_bgcolor='#101b2b',font_color='#f7efe3',margin=dict(l=0,r=0,t=10,b=0),coloraxis_colorbar_title='Music min')
st.plotly_chart(fig,use_container_width=True)

left,right=st.columns([1,1])
with left:
    st.subheader('🛂 Virtual passport')
    countries=summary['Country / region'].tolist()
    if countries:
        chosen=st.selectbox('Choose a destination',countries)
        entry=summary[summary['Country / region']==chosen].iloc[0]
        st.markdown(f'### 🎫 {chosen}')
        a,b=st.columns(2)
        a.metric('Music listened',f'{entry["Estimated listening minutes"]:,.1f} min')
        b.metric('Virtual visit',f'{entry["Virtual days"]:.2f} days')
        st.progress(float(entry['Share %'])/100)
        st.caption(f'{entry["Share %"]:.1f}% of estimated listening time in your selected date range')
with right:
    st.subheader('🎵 Where the music takes you')
    bar=px.bar(summary.head(12).sort_values('Estimated listening minutes'),x='Estimated listening minutes',y='Country / region',orientation='h',color='Estimated listening minutes',color_continuous_scale=['#4a7387','#f3c96e'])
    bar.update_layout(height=370,paper_bgcolor='#101b2b',plot_bgcolor='#101b2b',font_color='#f7efe3',showlegend=False,coloraxis_showscale=False,margin=dict(l=0,r=0,t=0,b=0))
    st.plotly_chart(bar,use_container_width=True)

st.divider()
st.subheader('🚗 Travel with me: one day at a time')
if len(view):
    date=st.select_slider('Choose a driving day',options=view.Date.dt.strftime('%b %d, %Y').tolist())
    dt=pd.to_datetime(date)
    day=view[view.Date.eq(dt)].iloc[0]
    dplays=plays[plays.Date.eq(dt)].sort_values('Estimated listening minutes',ascending=False)
    a,b,c=st.columns(3)
    a.metric('Morning',f'{day["Left home"]} → {day["Arrived"]}')
    b.metric('Return',f'{day["Afternoon departure"]} → {day["Afternoon arrival (estimated)"]}')
    c.metric('One-way drive',f'{day["Commute (minutes)"]} min')
    st.write(f'**Mood:** {day["Morning mood"]} → {day["Afternoon mood"]}  |  **Top speed:** {day["Morning top speed"]} / {day["Afternoon top speed"]}  |  **Parking:** {day["Parking"]}  |  **Traffic:** {day["Traffic"]}  |  **Medication:** {day["Meds"]}')
    st.write('**Soundtrack destinations:** '+', '.join(f'{r["Country / region"]} ({r["Estimated listening minutes"]:g} min)' for _,r in dplays.iterrows()))

st.divider()
st.subheader('💚 The emotional highway')
moods=pd.concat([view[['Date','Morning mood']].rename(columns={'Morning mood':'Mood'}).assign(Trip='Morning'),view[['Date','Afternoon mood']].rename(columns={'Afternoon mood':'Mood'}).assign(Trip='Afternoon')])
colors={'Calm':'#70a38b','Happy':'#e7b65b','Sour':'#b985a6','Stressed':'#d47767','Tired':'#7b9cb7','Irritated':'#df8971','Excited':'#eab968','Anxious':'#b47d9c'}
fig_mood=px.scatter(moods,x='Date',y='Trip',color='Mood',color_discrete_map=colors,category_orders={'Trip':['Afternoon','Morning']},hover_data=['Mood'])
fig_mood.update_traces(marker_size=12,marker_symbol='square')
fig_mood.update_layout(height=240,paper_bgcolor='#101b2b',plot_bgcolor='#101b2b',font_color='#f7efe3',legend_orientation='h',margin=dict(l=0,r=0,t=10,b=0))
st.plotly_chart(fig_mood,use_container_width=True)

c1,c2=st.columns(2)
with c1:
    st.subheader('⚡ Driving pulse')
    speed=view.melt(id_vars='Date',value_vars=['Morning top speed mph','Afternoon top speed mph'],var_name='Trip',value_name='Top speed (mph)')
    sf=px.line(speed,x='Date',y='Top speed (mph)',color='Trip',markers=True,color_discrete_sequence=['#e7b65b','#70a38b'])
    sf.update_layout(height=330,paper_bgcolor='#101b2b',plot_bgcolor='#101b2b',font_color='#f7efe3',margin=dict(l=0,r=0,t=10,b=0))
    st.plotly_chart(sf,use_container_width=True)
with c2:
    st.subheader('⏱️ The commute clock')
    cf=px.bar(view,x='Date',y='Commute (minutes)',color='Commute (minutes)',color_continuous_scale=['#70a38b','#e7b65b','#d47767'])
    cf.add_hline(y=38,line_dash='dash',line_color='#f7efe3',annotation_text='38-min reference')
    cf.update_layout(height=330,paper_bgcolor='#101b2b',plot_bgcolor='#101b2b',font_color='#f7efe3',coloraxis_showscale=False,margin=dict(l=0,r=0,t=10,b=0))
    st.plotly_chart(cf,use_container_width=True)

st.caption('Data ethics: The dataset combines two user-provided observations with simulated entries. Speed values describe observations, not targets. Virtual travel is a playful conversion, not actual travel.')
st.download_button('⬇️ Download filtered country summary',summary.to_csv(index=False).encode(),file_name='virtual_passport_summary.csv',mime='text/csv')
