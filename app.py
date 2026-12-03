import json
import os
from pathlib import Path
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

st.set_page_config(page_title='DanuStore · Tableros', page_icon='🛍️', layout='wide')
# Ruta relativa a este archivo: funciona en cualquier computadora y en share.streamlit.io
DATOS = Path(__file__).parent / 'data'

# ---------------------------------------------------------------------
# Catálogos de negocio (aquí puedes cambiar textos, colores y traducciones)
# ---------------------------------------------------------------------
SEGMENTOS = ['Sensibles al descuento', 'Posible pérdida', 'Leales frecuentes',
             'Alto ticket, calzado', 'Casual y accesorios, bajo ticket', 'Fitness, baja frecuencia']
# Nombre que se muestra de cada grupo; la descripción es el nombre original del modelo
NOMBRE = {s: f'Grupo {i}' for i, s in enumerate(SEGMENTOS, start=1)}
COLOR = {'Sensibles al descuento': '#E8913A', 'Posible pérdida': '#D65B5B', 'Leales frecuentes': '#4C72A8',
         'Alto ticket, calzado': '#7FB8B0', 'Casual y accesorios, bajo ticket': '#A87CA8',
         'Fitness, baja frecuencia': '#5FA35F'}
SUBCAT_ES = {'Bags': 'Bolsas', 'Belts': 'Cinturones', 'Boots': 'Botas', 'Bottoms': 'Jeans', 'Dresses': 'Vestidos',
             'Hats': 'Gorras', 'Jewelry': 'Joyería', 'Outerwear': 'Chamarras', 'Pants': 'Pantalones',
             'Sandals': 'Sandalias', 'Shirts': 'Playeras', 'Sneakers': 'Tenis', 'Tops': 'Blusas'}
CATEG_ES = {'Footwear': 'Calzado', 'Casual Wear': 'Ropa casual', 'Fitness Wear': 'Ropa deportiva',
            'Accessories': 'Accesorios'}
# Promoción en pocas palabras para la tabla (el texto completo del notebook aparece al pasar el mouse)
PROMO_CORTA = {'Sensibles al descuento': '3x2 o 2ª pieza al 50% con monto mínimo',
               'Posible pérdida': 'Cupón de regreso con compra mínima',
               'Leales frecuentes': 'Puntos o acceso anticipado, sin descuento',
               'Alto ticket, calzado': 'Lanzamientos y paquetes de calzado premium',
               'Casual y accesorios, bajo ticket': 'Accesorio a precio especial con prenda',
               'Fitness, baja frecuencia': 'Paquete fitness: prenda + calzado'}
# Simulador: la promoción de cada grupo y cómo mueve la venta.
#   tipo 'descuento'    -> cambia el gasto por compra (se cambia descuento por 3x2)
#   tipo 'compra_extra' -> quien acepta hace 1 compra más en el trimestre, con el descuento de la promoción
#   tipo 'frecuencia'   -> quien se inscribe compra más seguido; los puntos cuestan un % de lo que compra
#   tipo 'ticket'       -> quien acepta gasta más por compra (paquete o accesorio agregado)
SIM = {
    'Sensibles al descuento': dict(
        promo='3x2', tipo='descuento',
        sliders=[('% de clientes que pasan a 3x2', 0, 100, 30, 5), ('Descuento efectivo del 3x2 (%)', 0, 20, 8, 1)],
        supuesto='mismas piezas por compra; solo cambia el descuento.'),
    'Posible pérdida': dict(
        promo='cupón de regreso', tipo='compra_extra',
        sliders=[('% de clientes que regresan con el cupón', 0, 50, 15, 5), ('Valor del cupón (% de la compra)', 0, 30, 10, 1)],
        supuesto='cada cliente que regresa hace 1 compra en el trimestre con su gasto típico, menos el cupón.'),
    'Leales frecuentes': dict(
        promo='puntos y acceso anticipado', tipo='frecuencia',
        sliders=[('% de clientes que usan el programa', 0, 100, 40, 5), ('Compras extra por cliente (%)', 0, 30, 10, 1)],
        costo=0.03,
        supuesto='sin descuento; los puntos cuestan 3% de lo que compran los inscritos.'),
    'Alto ticket, calzado': dict(
        promo='paquete de calzado premium', tipo='ticket',
        sliders=[('% de clientes que compran el paquete', 0, 100, 20, 5), ('Aumento del gasto con el paquete (%)', 0, 50, 25, 5)],
        supuesto='el paquete sube el gasto de esa compra; mismas compras por trimestre.'),
    'Casual y accesorios, bajo ticket': dict(
        promo='accesorio a precio especial', tipo='ticket',
        sliders=[('% de clientes que agregan el accesorio', 0, 100, 25, 5), ('Aumento del gasto por el accesorio (%)', 0, 40, 15, 5)],
        supuesto='el accesorio se suma a la compra; mismas compras por trimestre.'),
    'Fitness, baja frecuencia': dict(
        promo='paquete fitness', tipo='compra_extra',
        sliders=[('% de clientes que compran el paquete', 0, 50, 20, 5), ('Descuento del paquete (%)', 0, 30, 10, 1)],
        supuesto='cada cliente que compra el paquete hace 1 compra extra en el trimestre, con el descuento del paquete.'),
}
METODO_CORTO = {'LightGBM': 'Modelo ML (LightGBM)', 'Filtrado colaborativo (ítems)': 'Filtrado colaborativo',
                'Filtrado colaborativo (SVD)': 'Filtrado colaborativo', 'Popularidad': 'Lo más vendido'}
MESES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic']
TEMPORADA = {12: 'Invierno', 1: 'Invierno', 2: 'Invierno', 3: 'Primavera', 4: 'Primavera', 5: 'Primavera',
             6: 'Verano', 7: 'Verano', 8: 'Verano', 9: 'Otoño', 10: 'Otoño', 11: 'Otoño'}
COLOR_TEMP = {'Invierno': '#4E79A7', 'Primavera': '#E15759', 'Verano': '#76B7B2', 'Otoño': '#F28E2B'}
# Estados que forman cada región de venta (aproximado: las zonas metropolitanas se pintan sobre su estado)
ESTADOS_REGION = {
    'Ciudad de México': ['MX-CMX', 'MX-MEX'],
    'Zona Metropolitana de Monterrey': ['MX-NLE'],
    'Zona Metropolitana de Guadalajara': ['MX-JAL'],
    'Bajío': ['MX-GUA', 'MX-QUE', 'MX-AGU', 'MX-MIC'],
    'Noroeste': ['MX-BCN', 'MX-BCS', 'MX-SON', 'MX-SIN', 'MX-CHH', 'MX-DUR'],
    'Sureste': ['MX-YUC', 'MX-ROO', 'MX-CAM', 'MX-TAB', 'MX-VER'],
    'Sur': ['MX-GRO', 'MX-OAX', 'MX-CHP'],
}
REGION_DE_ESTADO = {e: r for r, es in ESTADOS_REGION.items() for e in es}
REGION_CORTA = {'Zona Metropolitana de Monterrey': 'ZM Monterrey', 'Zona Metropolitana de Guadalajara': 'ZM Guadalajara',
                'Ciudad de México': 'CDMX'}


def corto(s):
    """Nombre nuevo del grupo (se usa en filtros, simulador, gráfica y tablas)."""
    return NOMBRE.get(s, s)


def nombre_y_desc(s, tam='.7rem'):
    """Nombre en negritas y, abajo, la descripción (el nombre original) en gris."""
    return f'<b>{corto(s)}</b><br><span style="color:#888;font-size:{tam};font-weight:400">{s}</span>'


def grupo_es(g):
    """'Sneakers Premium' -> 'Tenis Premium'."""
    sub, _, nivel = str(g).rpartition(' ')
    return f'{SUBCAT_ES.get(sub, sub)} {nivel}'


LARGO = {corto(s): s for s in SEGMENTOS}

st.markdown("""
<style>
.block-container {padding-top: 3rem !important; padding-bottom: 0 !important; max-width: 100% !important;}
div[data-testid="stVerticalBlock"] {gap: .45rem;}
h3 {padding: 0 0 .2rem 0 !important; margin: 0 !important;}
h4 {padding: 0 !important; margin: 0 !important; font-size: 1.02rem !important;}
.kpi-v {font-size: 1.5rem; font-weight: 600; line-height: 1.1;}
.kpi-s {font-size: .85rem; color: #888; font-weight: 400;}
.kpi-l {font-size: .78rem; color: #777;}
.kpi-d {font-size: .74rem; margin-left: 6px;}
.sube {color: #2E7D32;} .baja {color: #C62828;}
[data-testid="stMetricValue"] {font-size: 1.35rem;}
[data-testid="stMetricLabel"] p {font-size: .75rem;}
.pill {display:inline-block; padding:0 6px; margin:1px; border-radius:10px; font-size:.7rem; border:1px solid;}
.dot {display:inline-block; width:9px; height:9px; border-radius:2px; margin-right:5px;}
table.tab {width:100%; border-collapse:collapse; font-size:.78rem; margin-top:.35rem;}
td.pills {white-space:nowrap;}
td.promo {font-size:.72rem; color:#444; line-height:1.25;}
table.tab th {text-align:left; color:#777; font-weight:500; padding:3px; border-bottom:1px solid #ddd;}
table.tab td {padding:4px 3px; border-bottom:1px solid #f0f0f0; vertical-align:middle;}
table.tab td:first-child {white-space:nowrap;}
td.bueno {background:#B9E4BC; color:#1B5E20; font-weight:600;}
td.malo {background:#F8C9C4; color:#B71C1C; font-weight:600;}
.badge {display:inline-block; padding:1px 8px; border-radius:10px; font-size:.74rem;
        background:#FFF4E5; color:#B26A00; border:1px solid #F5C27A;}
.nota {font-size:.76rem; color:#555; background:#F4F7FB; border-radius:8px; padding:6px 9px;}

/* Pantalla 1: KPIs + fila de arriba llenan la ventana. Pantalla 2 (scroll): fila de abajo completa. */
.st-key-d1a, .st-key-d1b, .st-key-p1a, .st-key-p1b {flex: 0 0 auto !important; height: max(400px, calc(100vh - 205px)) !important;}
.st-key-d2a, .st-key-d2b, .st-key-d2c, .st-key-p2a, .st-key-p2b, .st-key-p2c {flex: 0 0 auto !important; height: max(380px, calc(100vh - 2.6rem)) !important; margin-top: 1.2rem;}
[class*="st-key-d"] > .stElementContainer:has(.stPlotlyChart), [class*="st-key-p"] > .stElementContainer:has(.stPlotlyChart) {flex: 1 1 0 !important; min-height: 0 !important;}
[class*="st-key-d"] [data-testid="stFullScreenFrame"]:has(.stPlotlyChart), [class*="st-key-p"] [data-testid="stFullScreenFrame"]:has(.stPlotlyChart) {height: 100% !important;}
.st-key-p1a > .stElementContainer:has(table.tab), .st-key-p2b > .stElementContainer:has(table.tab) {flex: 1 1 0 !important; min-height: 0 !important;}
.st-key-p1a .stElementContainer div:has(table.tab), .st-key-p2b .stElementContainer div:has(table.tab) {height: 100% !important;}
.st-key-p1a table.tab, .st-key-p2b table.tab {height: calc(100% - 1.4rem) !important;}
table.tab tr:first-child {height: 1px;}
.st-key-p1a table.tab, .st-key-p2b table.tab {font-size: .86rem;}
.st-key-p1a td.promo {font-size: .8rem;} .st-key-p1a .pill {font-size: .76rem; padding: 1px 7px;}
.block-container {padding-bottom: .6rem !important;}
/* Tarjetas de gráficas con borde más marcado */
.st-key-d1a, .st-key-d1b, .st-key-d2a, .st-key-d2b, .st-key-d2c,
.st-key-p1a, .st-key-p1b, .st-key-p2a, .st-key-p2b, .st-key-p2c,
[class*="st-key-kpi_"] {
    border: 2px solid #8F99A6 !important;
}
/* Fila de "Oferta por grupo" + simulador: la tarjeta crece con la tabla en lugar de que la tabla se desborde */
.st-key-p1a, .st-key-p1b {height: auto !important; min-height: max(400px, calc(100vh - 205px)) !important;}
.st-key-p1a > .stElementContainer:has(table.tab) {flex: 0 0 auto !important;}
.st-key-p1a .stElementContainer div:has(table.tab), .st-key-p1a table.tab {height: auto !important;}
.st-key-p1a td:first-child {white-space: normal;}

/* ---- Responsivo: cuando no cabe (barra lateral abierta o pantalla chica), las tarjetas bajan de renglón ---- */
div[data-testid="stHorizontalBlock"]:has(> div[data-testid="stColumn"] :is(.st-key-d1a, .st-key-d2a, .st-key-p1a, .st-key-p2a)),
div[data-testid="stHorizontalBlock"]:has(> div[data-testid="stColumn"] [class*="st-key-kpi_"]) {
    flex-wrap: wrap !important;
}
/* Ancho mínimo de cada tarjeta antes de bajar al siguiente renglón */
div[data-testid="stColumn"]:has(.st-key-p1a) {min-width: min(100%, 640px) !important;}
div[data-testid="stColumn"]:has(.st-key-p1b) {min-width: min(100%, 480px) !important;}
div[data-testid="stColumn"]:has(:is(.st-key-d1a, .st-key-d1b)) {min-width: min(100%, 440px) !important;}
div[data-testid="stColumn"]:has(:is(.st-key-d2a, .st-key-d2b, .st-key-d2c, .st-key-p2a, .st-key-p2b, .st-key-p2c)) {
    min-width: min(100%, 380px) !important;}
div[data-testid="stColumn"]:has(> div [class*="st-key-kpi_"]) {min-width: min(100%, 190px) !important;}
/* La tabla nunca se sale de su tarjeta: las etiquetas de productos bajan de renglón y, si aun así no cabe, scroll */
td.pills {white-space: normal !important;}
.pill {white-space: nowrap;}
.st-key-p1a .stElementContainer div:has(> table.tab), .st-key-p2b .stElementContainer div:has(> table.tab) {overflow-x: auto;}
</style>""", unsafe_allow_html=True)

CFG = {'displayModeBar': False}


def estilo(fig, alto):
    fig.update_layout(height=alto, autosize=True, margin=dict(l=8, r=8, t=8, b=8), showlegend=False,
                      plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)', font=dict(size=12))
    return fig


def kpi(col, valor, etiqueta, sufijo='', ayuda=None, delta=None, menos_es_mejor=False):
    d = ''
    if delta is not None and pd.notna(delta) and abs(delta) < 0.0005:
        d = "<span class='kpi-d' style='color:#888'>= 0.0%</span>"
    elif delta is not None and pd.notna(delta):
        bueno = (delta < 0) if menos_es_mejor else (delta > 0)
        d = f"<span class='kpi-d {'sube' if bueno else 'baja'}'>{'▲' if delta > 0 else '▼'} {delta:+.1%}</span>"
    # La key da a cada tarjeta de KPI la clase st-key-kpi_..., que usa el CSS para el borde
    with col.container(border=True, key='kpi_' + ''.join(ch for ch in etiqueta if ch.isalnum())):
        st.markdown(f"<div class='kpi-v'>{valor}<span class='kpi-s'>{sufijo}</span>{d}</div>"
                    f"<div class='kpi-l'>{etiqueta}</div>", unsafe_allow_html=True, help=ayuda)


# ---------------------------------------------------------------------
# Datos
# ---------------------------------------------------------------------
@st.cache_data
def cargar():
    lineas = pd.read_parquet(f'{DATOS}/ventas_desc.parquet')
        # El archivo 2025 viene cortado en el límite de filas de Excel:
    # comparar 2024 solo con el mismo rango de transacciones
    id_num = lineas['transaction_id'].astype(str).str[-7:].astype(int)
    tope = id_num[lineas['fecha'].dt.year == 2025].max()
    lineas = lineas[(lineas['fecha'].dt.year != 2024) | (id_num <= tope)].reset_index(drop=True)
    lineas['region'] = lineas['region'].astype(object).fillna('Sin región').astype(str)
    lineas['categoria'] = lineas['category'].astype(str).map(CATEG_ES).fillna(lineas['category'].astype(str))
    lineas['anio'] = lineas['fecha'].dt.year
    # Una fila por compra (ticket)
    tickets = lineas.groupby('transaction_id', observed=True).agg(
        fecha=('fecha', 'first'), client_id=('client_id', 'first'), region=('region', 'first'),
        monto=('monto', 'sum'), lista=('lista', 'sum'), unidades=('unidades', 'sum'))
    tickets['descuento'] = (1 - tickets['monto'] / tickets['lista']).where(tickets['lista'] > 0)
    # Rangos fijos de descuento (quintiles de todas las compras) para que las etiquetas no cambien con los filtros
    cortes = tickets['descuento'].quantile([0, .2, .4, .6, .8, 1]).to_numpy(copy=True)
    cortes[0], cortes[-1] = cortes[0] - 1e-9, cortes[-1] + 1e-9
    etiquetas = [f'{max(a, 0) * 100:.0f}–{b * 100:.0f}%' for a, b in zip(cortes[:-1], cortes[1:])]
    geo = None
    if os.path.exists(f'{DATOS}/mexico_states.geojson'):
        geo = json.load(open(f'{DATOS}/mexico_states.geojson', encoding='utf-8'))
    return lineas, tickets, cortes, etiquetas, geo


@st.cache_data
def cargar_predictivo():
    """Resultados de los modelos (GMM y recomendador). Solo existen si ya se corrió todo el notebook."""
    if not (os.path.exists(f'{DATOS}/clientes.parquet') and os.path.exists(f'{DATOS}/meta.json')):
        return None, None
    return pd.read_parquet(f'{DATOS}/clientes.parquet'), json.load(open(f'{DATOS}/meta.json', encoding='utf-8'))


LINEAS, TICKETS, CORTES, ETIQ, GEO = cargar()


def grafica_descuento(tk, alto):
    """Más descuento, mismo volumen: gasto y piezas por compra según el descuento del ticket."""
    t = tk.assign(rango=pd.cut(tk['descuento'], CORTES, labels=ETIQ))
    ef = t.groupby('rango', observed=False).agg(ticket=('monto', 'mean'), piezas=('unidades', 'mean'))
    fig = make_subplots(specs=[[{'secondary_y': True}]])
    fig.add_trace(go.Bar(x=ETIQ, y=ef['ticket'], marker_color=['#2F4B7C', '#3E5F96', '#5677AD', '#7E9CC8', '#AFC4E3'],
                         text=[f'${v:,.0f}' for v in ef['ticket']], textposition='inside',
                         hovertemplate='Descuento %{x}<br>Gasto por compra $%{y:,.0f}<extra></extra>'),
                  secondary_y=False)
    fig.add_trace(go.Scatter(x=ETIQ, y=ef['piezas'], mode='lines+markers+text', line_color='#E8913A',
                             text=[f'{v:.1f} pzas' for v in ef['piezas']], textposition='top center',
                             textfont=dict(color='#B26A00', size=11), cliponaxis=False,
                             hovertemplate='%{y:.2f} piezas por compra<extra></extra>'), secondary_y=True)
    fig.update_yaxes(secondary_y=False, title='Gasto por compra ($)', tickprefix='$',
                     range=[0, ef['ticket'].max() * 1.75], showgrid=False)
    fig.update_yaxes(secondary_y=True, visible=False, range=[-ef['piezas'].max() * 3.2, ef['piezas'].max() * 1.12])
    fig.update_xaxes(tickangle=0, title='Descuento de la compra (%)')
    cambio = ef['ticket'].iloc[-1] / ef['ticket'].iloc[0] - 1
    fig.add_annotation(x=ETIQ[-1], y=ef['ticket'].max() * 1.3, text=f'{cambio:+.0%} gasto', showarrow=False,
                       bordercolor='#E8913A', borderwidth=1, bgcolor='#FFF4E5', font=dict(color='#B26A00'))
    fig = estilo(fig, alto)
    fig.update_layout(margin=dict(t=22))
    return fig


def limpiar_filtros(valores):
    """Botón 'Borrar filtros'.
    - Filtros de la barra lateral: se les asigna su valor inicial (así también se actualiza lo que se ve en el menú).
    - Selección en el mapa y en la gráfica de grupos: se cambia la key de esas gráficas para que se dibujen de nuevo
      sin nada seleccionado (una gráfica no se puede limpiar asignándole un valor)."""
    for clave, valor in valores.items():
        st.session_state[clave] = valor
    st.session_state.pop('_firma_mapa', None)
    st.session_state['reinicio'] = st.session_state.get('reinicio', 0) + 1


def clave_grafica(nombre):
    """Key de una gráfica seleccionable; cambia cada vez que se borran los filtros."""
    return f'{nombre}_{st.session_state.get("reinicio", 0)}'


# ---------------------------------------------------------------------
# Selector de tablero
# ---------------------------------------------------------------------
st.sidebar.markdown('### DanuStore')
tablero = st.sidebar.radio('Tablero', ['Descriptivo: ventas', 'Predictivo: campañas'], label_visibility='collapsed')
st.sidebar.divider()

# =====================================================================
# TABLERO 1 · DESCRIPTIVO
# =====================================================================
if tablero.startswith('Descriptivo'):
    anios = sorted(LINEAS['anio'].unique())
    regiones = sorted(LINEAS['region'].astype(str).unique())

    # Clic en el mapa: se convierte en el filtro de región (antes de dibujar el filtro)
    ev = st.session_state.get(clave_grafica('mapa'))
    puntos = (ev or {}).get('selection', {}).get('points', []) if ev else []
    firma = tuple(p.get('location') for p in puntos if p.get('location'))
    if firma and firma != st.session_state.get('_firma_mapa'):
        st.session_state['_firma_mapa'] = firma
        nueva = REGION_DE_ESTADO.get(firma[-1])
        if nueva in regiones:
            st.session_state['f_region'] = nueva

    st.sidebar.markdown('#### Filtros')
    anio = st.sidebar.selectbox('Año', anios[::-1], key='d_anio')
    f_region = st.sidebar.selectbox('Región', ['Todas'] + regiones, key='f_region')
    f_cat = st.sidebar.selectbox('Categoría', ['Todas'] + sorted(LINEAS['categoria'].unique()), key='d_cat')
    f_temp = st.sidebar.selectbox('Temporada', ['Todas', 'Invierno', 'Primavera', 'Verano', 'Otoño'], key='d_temp')
    st.sidebar.button('Borrar filtros', icon=':material/filter_alt_off:', width='stretch', on_click=limpiar_filtros,
                      args=({'d_anio': anios[-1], 'f_region': 'Todas', 'd_cat': 'Todas', 'd_temp': 'Todas'},))
    st.sidebar.caption('Tip: da clic en un estado del mapa para filtrar todo el tablero por su región.')

    def filtrar(df, con_region=True):
        if con_region and f_region != 'Todas':
            df = df[df['region'] == f_region]
        if f_cat != 'Todas':
            df = df[df['categoria'] == f_cat]
        if f_temp != 'Todas':
            df = df[df['fecha'].dt.month.map(TEMPORADA) == f_temp]
        return df

    def a_tickets(df):
        return df.groupby('transaction_id', observed=True).agg(
            fecha=('fecha', 'first'), client_id=('client_id', 'first'), monto=('monto', 'sum'),
            lista=('lista', 'sum'), unidades=('unidades', 'sum'))

    base_d = filtrar(LINEAS)
    act = base_d[base_d['anio'] == anio]
    ant = base_d[base_d['anio'] == anio - 1]
    if act.empty:
        st.warning('No hay ventas con esa combinación de filtros.')
        st.stop()
    tk, tk_ant = a_tickets(act), a_tickets(ant)
    tk['descuento'] = (1 - tk['monto'] / tk['lista']).where(tk['lista'] > 0)

    def kpis(t):
        if t.empty:
            return None
        return {'ventas': t['monto'].sum(), 'ticket': t['monto'].mean(), 'piezas': t['unidades'].mean(),
                'clientes': t['client_id'].nunique(), 'desc': 1 - t['monto'].sum() / t['lista'].sum()}

    k, kp = kpis(tk), kpis(tk_ant)

    def var(c):
        return (k[c] / kp[c] - 1) if kp else None

    st.markdown('### Pulso de ventas: dónde, cuándo y cuánto compran nuestros clientes')
    filtros_txt = ' · '.join(x for x in [f_region if f_region != 'Todas' else '', f_cat if f_cat != 'Todas' else '',
                                          f_temp if f_temp != 'Todas' else ''] if x)
    st.caption(f'Ventas {anio}' + (f' comparadas contra {anio - 1}' if kp else '')
               + (f' · Filtros: **{filtros_txt}**' if filtros_txt else ''))

    c = st.columns(5)
    kpi(c[0], f'${k["ventas"] / 1e6:,.1f} M', 'Ventas totales ($)', delta=var('ventas'))
    kpi(c[1], f'${k["ticket"]:,.0f}', 'Ticket promedio ($ por compra)', delta=var('ticket'))
    kpi(c[2], f'{k["piezas"]:.2f}', 'Piezas por compra (unidades)', delta=var('piezas'))
    kpi(c[3], f'{k["clientes"]:,}', 'Clientes que compraron (#)', delta=var('clientes'),
        ayuda='En 2025 no hubo clientes nuevos: todos ya habían comprado en 2024.')
    kpi(c[4], f'{k["desc"]:.1%}', 'Descuento promedio (%)', delta=var('desc'), menos_es_mejor=True)

    # ---- Fila 1: mapa | ventas por mes ----
    r1a, r1b = st.columns([1, 1.45])
    with r1a.container(border=True, key='d1a'):
        st.markdown('#### Ventas por región ($)', help='Clic en un estado = filtra por su región. Las zonas '
                                                        'metropolitanas se pintan sobre su estado completo.')
        base_mapa = filtrar(LINEAS, con_region=False)
        por_reg = base_mapa[base_mapa['anio'] == anio].groupby('region', observed=True)['monto'].sum()
        if GEO is not None:
            todos = [f['properties']['id'] for f in GEO['features']]
            filas = [(e, REGION_DE_ESTADO.get(e)) for e in todos]
            dm = pd.DataFrame(filas, columns=['estado', 'region'])
            dm['ventas'] = dm['region'].map(por_reg)
            dm['nombre'] = [next(f['properties']['name'] for f in GEO['features'] if f['properties']['id'] == e)
                            for e in dm['estado']]
            con = dm[dm['ventas'].notna()]
            sin = dm[dm['ventas'].isna()]
            fig = go.Figure()
            fig.add_trace(go.Choropleth(geojson=GEO, featureidkey='properties.id', locations=sin['estado'],
                                        z=[0] * len(sin), showscale=False,
                                        colorscale=[[0, '#EEEEEE'], [1, '#EEEEEE']], marker_line_color='white',
                                        hovertemplate='%{text}<br>Sin región de venta<extra></extra>',
                                        text=sin['nombre']))
            opac = [1 if f_region in ('Todas', r) else 0.25 for r in con['region']]
            fig.add_trace(go.Choropleth(geojson=GEO, featureidkey='properties.id', locations=con['estado'],
                                        z=con['ventas'] / 1e6, colorscale=['#C6DBEF', '#6BAED6', '#2171B5', '#08306B'],
                                        marker_line_color='white', marker_line_width=0.6,
                                        marker_opacity=opac,
                                        customdata=con[['region', 'nombre']].values,
                                        colorbar=dict(title='M$', thickness=8, len=0.7, x=0.95),
                                        hovertemplate='<b>%{customdata[0]}</b> · %{customdata[1]}<br>'
                                                      'Ventas: $%{z:,.1f} M<extra></extra>'))
            fig.update_geos(fitbounds='locations', visible=False, bgcolor='rgba(0,0,0,0)')
            fig.update_layout(dragmode=False)
            st.plotly_chart(estilo(fig, None), height='stretch', on_select='rerun',
                            selection_mode='points', key=clave_grafica('mapa'), config=CFG)
        else:
            s = por_reg.sort_values()
            fig = go.Figure(go.Bar(x=s.values / 1e6, y=[REGION_CORTA.get(r, r) for r in s.index], orientation='h',
                                   marker_color='#2171B5', hovertemplate='%{y}: $%{x:,.1f} M<extra></extra>'))
            fig.update_xaxes(title='Ventas (millones $)')
            st.plotly_chart(estilo(fig, None), height='stretch', config=CFG)

    with r1b.container(border=True, key='d1b'):
        st.markdown(f'#### Ventas por mes: {anio} vs {anio - 1} ($)')
        m_act = tk.groupby(tk['fecha'].dt.month)['monto'].sum()
        fig = go.Figure()
        if not tk_ant.empty:
            m_ant = tk_ant.groupby(tk_ant['fecha'].dt.month)['monto'].sum()
            fig.add_trace(go.Scatter(x=[MESES[m - 1] for m in m_ant.index], y=m_ant.values / 1e6, name=str(anio - 1),
                                     mode='lines', line=dict(color='#8A8F98', width=2, dash='dash'),
                                     hovertemplate=f'{anio - 1}: $%{{y:,.2f}} M<extra></extra>'))
        fig.add_trace(go.Scatter(x=[MESES[m - 1] for m in m_act.index], y=m_act.values / 1e6, name=str(anio),
                                 mode='lines+markers', line=dict(color='#2171B5', width=3),
                                 hovertemplate=f'{anio}: $%{{y:,.2f}} M<extra></extra>'))
        fig.update_yaxes(title='Ventas (millones $)', tickprefix='$', gridcolor='rgba(128,128,128,.18)')
        fig.update_layout(hovermode='x unified')
        fig = estilo(fig, None)
        fig.update_layout(showlegend=True, legend=dict(orientation='h', y=1.08, x=0))
        st.plotly_chart(fig, height='stretch', config=CFG)

    # ---- Fila 2: categoría | descuento | clientes por mes ----
    r2a, r2b, r2c = st.columns([1, 1.15, 1])
    with r2a.container(border=True, key='d2a'):
        st.markdown('#### Ventas por categoría ($)')
        cat_act = act.groupby('categoria')['monto'].sum().sort_values()
        cat_ant = ant.groupby('categoria')['monto'].sum().reindex(cat_act.index)
        fig = go.Figure()
        if cat_ant.notna().any():
            fig.add_trace(go.Bar(y=cat_act.index, x=cat_ant.values / 1e6, orientation='h', name=str(anio - 1),
                                 marker_color='#C9CED6', hovertemplate=f'{anio - 1}: $%{{x:,.1f}} M<extra></extra>'))
        fig.add_trace(go.Bar(y=cat_act.index, x=cat_act.values / 1e6, orientation='h', name=str(anio),
                             marker_color='#2171B5', text=[f'${v / 1e6:,.1f} M' for v in cat_act.values],
                             textposition='outside', cliponaxis=False,
                             hovertemplate=f'{anio}: $%{{x:,.1f}} M<extra></extra>'))
        fig.update_xaxes(title='Ventas (millones $)', range=[0, max(cat_act.max(), cat_ant.max() if cat_ant.notna().any() else 0) / 1e6 * 1.25])
        fig = estilo(fig, None)
        fig.update_layout(showlegend=True, barmode='group', bargap=0.25, margin=dict(t=30),
                          legend=dict(orientation='h', yanchor='bottom', y=1.0, x=0, traceorder='reversed'))
        st.plotly_chart(fig, height='stretch', config=CFG)

    with r2b.container(border=True, key='d2b'):
        st.markdown('#### Más descuento, mismo volumen',
                    help='Las compras se agrupan en 5 rangos de descuento. Barras = gasto por compra ($); línea '
                         'naranja = piezas por compra. Más descuento no hace que se lleven más piezas.')
        st.plotly_chart(grafica_descuento(tk, None), height='stretch', config=CFG)

    with r2c.container(border=True, key='d2c'):
        st.markdown('#### Clientes que compran por mes (#)', help='Colores = temporada del año.')
        cm = tk.groupby(tk['fecha'].dt.month)['client_id'].nunique()
        fig = go.Figure(go.Bar(x=[MESES[m - 1] for m in cm.index], y=cm.values,
                               marker_color=[COLOR_TEMP[TEMPORADA[m]] for m in cm.index],
                               customdata=[TEMPORADA[m] for m in cm.index],
                               hovertemplate='%{x} · %{customdata}<br>%{y:,} clientes<extra></extra>'))
        fig.update_yaxes(title='Clientes (#)', gridcolor='rgba(128,128,128,.18)')
        fig.update_xaxes(tickangle=0)
        st.plotly_chart(estilo(fig, None), height='stretch', config=CFG)
    st.stop()

# =====================================================================
# TABLERO 2 · PREDICTIVO
# =====================================================================
clientes, META = cargar_predictivo()
if clientes is None:
    st.markdown('### Plan de campañas: a quién contactar, qué ofrecer y con qué promoción')
    st.info('Faltan los resultados de los modelos (data/clientes.parquet y data/meta.json). Se generan al correr el '
            'notebook notebooks/Evidencia_2_Equipo5_v2_tablero.ipynb; cópialos a la carpeta data/ y da clic en Rerun.')
    st.stop()
SUBCATS = sorted(c.replace('compro_', '') for c in clientes.columns if c.startswith('compro_'))
METODO = META['metodo_rec']
HIT_METODO = {'LightGBM': 'hit_lightgbm', 'Filtrado colaborativo (ítems)': 'hit_cf_items',
              'Filtrado colaborativo (SVD)': 'hit_cf_svd', 'Popularidad': 'hit_popularidad'}[METODO]
# Segmento estable = el % de clientes que sigue en el mismo grupo año contra año es al menos el doble de lo esperado por azar
ESTABLES = {s for s, v in META['estabilidad'].items() if v >= 2 * META['estabilidad_azar']}

st.sidebar.markdown('#### Filtros')
f_seg = st.sidebar.selectbox('Segmento', ['Todos'] + SEGMENTOS, format_func=corto, key='p_seg')


def filtro(etiqueta, columna):
    return st.sidebar.selectbox(etiqueta, ['Todos'] + sorted(clientes[columna].dropna().unique()),
                                key=f'p_{columna}')


f_zona = filtro('Zona', 'Zona_geografica')
f_gen = filtro('Género', 'Genero')
f_canal = filtro('Canal preferido', 'Canal_preferido')
f_catc = filtro('Categoría de cliente', 'Categoria_cliente')
f_desc = filtro('Uso de descuento', 'Uso_descuentos')
f_sub = st.sidebar.selectbox('Subcategoría que compró', ['Todos'] + SUBCATS,
                             format_func=lambda s: SUBCAT_ES.get(s, s), key='p_sub')
st.sidebar.button('Borrar filtros', icon=':material/filter_alt_off:', width='stretch', on_click=limpiar_filtros,
                  args=({k: 'Todos' for k in ['p_seg', 'p_Zona_geografica', 'p_Genero', 'p_Canal_preferido',
                                              'p_Categoria_cliente', 'p_Uso_descuentos', 'p_sub']},))
st.sidebar.caption('Tip: da clic en una barra de "Grupos de clientes" para filtrar todo el tablero por ese grupo '
                   '(doble clic para quitarlo).')

base = clientes
for col, val in [('Zona_geografica', f_zona), ('Genero', f_gen), ('Canal_preferido', f_canal),
                 ('Categoria_cliente', f_catc), ('Uso_descuentos', f_desc)]:
    if val != 'Todos':
        base = base[base[col] == val]
if f_sub != 'Todos':
    base = base[base[f'compro_{f_sub}'] == 1]
if base.empty:
    st.warning('No hay clientes con esa combinación de filtros.')
    st.stop()


def segmento_clic():
    ev = st.session_state.get(clave_grafica('graf_grupos'))
    if not ev:
        return None
    puntos = ev.get('selection', {}).get('points', [])
    return LARGO.get(puntos[0].get('y')) if puntos else None


seg_activo = f_seg if f_seg != 'Todos' else segmento_clic()
sel = base if seg_activo is None else base[base['segmento'] == seg_activo]
tk_sel = TICKETS[TICKETS['client_id'].isin(sel.index)]

st.markdown('### Plan de campañas: a quién contactar, qué ofrecer y con qué promoción')
st.caption(f'Ventas {META["periodo"]} · Grupos: modelo GMM · Recomendación: {METODO_CORTO.get(METODO, METODO)}'
           + (f' · Viendo: **{corto(seg_activo)}**' if seg_activo else ''))

k = st.columns(5)
kpi(k[0], f'{len(sel):,}', 'Clientes (#)')
kpi(k[1], f'${tk_sel["monto"].mean():,.0f}', 'Gasto por compra ($)')
kpi(k[2], f'{1 - tk_sel["monto"].sum() / tk_sel["lista"].sum():.1%}', 'Descuento promedio (%)')
kpi(k[3], f'{(sel["prob_max"] < 0.6).mean():.0%}', 'Perfil mixto (% clientes)',
    ayuda='Clientes que el modelo no asigna con claridad a un solo grupo (probabilidad menor a 60%).')
kpi(k[4], f'{sel[HIT_METODO].mean() * 100:.0f}', 'Aciertos de recomendación', sufijo=' / 100',
    ayuda='De cada 100 clientes, cuántos compraron al menos 1 de los 3 productos recomendados el trimestre siguiente '
          '(clientes que el modelo no vio).')

# ---- Fila 1: oferta | simulador ----
a1, a2 = st.columns([1.3, 1])
with a1.container(border=True, key='p1a'):
    st.markdown('#### Oferta por grupo', help='Promoción sugerida para cada grupo y los 3 productos (subcategoría y '
                                               'nivel de precio) que más se le recomiendan, solo con existencias. '
                                               'El % es la parte de los clientes del grupo que recibe ese producto '
                                               'entre sus 3 recomendaciones.')
    recs = base.melt(id_vars='segmento', value_vars=['recomendacion_1', 'recomendacion_2', 'recomendacion_3'],
                     value_name='grupo').dropna(subset=['grupo'])
    n_seg = base['segmento'].value_counts()
    promo = base.groupby('segmento')['promocion'].first()
    filas = ''
    for s in SEGMENTOS:
        if s not in n_seg.index:
            continue
        top = recs[recs['segmento'] == s]['grupo'].value_counts().head(3) / n_seg[s]
        pills = ''.join(f'<span class="pill" style="border-color:{COLOR[s]};background:{COLOR[s]}22">'
                        f'{grupo_es(g)} {v:.0%}</span>' for g, v in top.items())
        estilo_fila = '' if seg_activo in (None, s) else 'style="opacity:.4"'
        filas += (f'<tr {estilo_fila}><td><span class="dot" style="background:{COLOR[s]}"></span><b>{corto(s)}</b>'
                  f'<br><span style="color:#888;font-size:.7rem">{s} · {n_seg[s]:,} clientes</span></td>'
                  f'<td class="promo" title="{promo[s]}">{PROMO_CORTA.get(s, promo[s])}</td>'
                  f'<td class="pills">{pills}</td></tr>')
    st.markdown('<table class="tab"><tr><th>Grupo</th><th>Promoción</th><th>Top 3 productos (% del grupo)</th></tr>'
                f'{filas}</table>', unsafe_allow_html=True)
    if recs['grupo'].nunique() <= 3:
        st.caption('Con el método que ganó la evaluación, todos los grupos reciben los mismos 3 productos: la '
                   'diferencia entre grupos está en la **promoción**, no en el producto.')

with a2.container(border=True, key='p1b'):
    titulo_sim = st.empty()  # el título depende del grupo elegido abajo
    s1, s2 = st.columns([1, 1.15])
    with s1:
        seg_sim = st.selectbox('Grupo', SEGMENTOS, index=SEGMENTOS.index(seg_activo) if seg_activo else 0,
                               format_func=corto)
        cfg = SIM[seg_sim]
        i_seg = SEGMENTOS.index(seg_sim)
        # Cada grupo tiene sus propios sliders (key distinta), así cada uno arranca con sus valores por defecto
        pct, efecto = [st.slider(etq, mn, mx, val, paso, key=f'sim_{i_seg}_{j}') / 100
                       for j, (etq, mn, mx, val, paso) in enumerate(cfg['sliders'])]
    titulo_sim.markdown(f'#### Simulador de campaña: {cfg["promo"]} para {corto(seg_sim)}')
    etiqueta_promo = f'Con {cfg["promo"]}'
    g = base[base['segmento'] == seg_sim]
    with s2:
        if g.empty:
            st.info('Este grupo no tiene clientes con los filtros actuales.')
        else:
            hoy = g['ticket_promedio'].median()                 # gasto por compra típico
            compras_hoy = len(g) * g['compras_trim'].median()   # compras del grupo por trimestre
            venta_hoy = hoy * compras_hoy
            if cfg['tipo'] == 'descuento':
                precio_lista = hoy / (1 - g['descuento_medio'].median())
                ticket_nuevo = hoy + pct * (precio_lista * (1 - efecto) - hoy)
                compras_nuevas = compras_hoy
                venta_nueva = ticket_nuevo * compras_nuevas
            elif cfg['tipo'] == 'compra_extra':
                ticket_nuevo = hoy
                compras_nuevas = compras_hoy + pct * len(g)
                venta_nueva = venta_hoy + pct * len(g) * hoy * (1 - efecto)
            elif cfg['tipo'] == 'frecuencia':
                ticket_nuevo = hoy
                compras_nuevas = compras_hoy * (1 + pct * efecto)
                venta_nueva = venta_hoy * (1 + pct * efecto) - pct * venta_hoy * (1 + efecto) * cfg['costo']
            else:  # 'ticket'
                ticket_nuevo = hoy * (1 + pct * efecto)
                compras_nuevas = compras_hoy
                venta_nueva = ticket_nuevo * compras_nuevas
            m = st.columns(2)
            if cfg['tipo'] in ('descuento', 'ticket'):
                m[0].metric('Gasto/compra hoy', f'${hoy:,.0f}')
                m[1].metric(etiqueta_promo, f'${ticket_nuevo:,.0f}', f'{ticket_nuevo / hoy - 1:+.1%}')
            else:
                m[0].metric('Compras/trim. hoy', f'{compras_hoy:,.0f}')
                m[1].metric(etiqueta_promo, f'{compras_nuevas:,.0f}', f'{compras_nuevas / compras_hoy - 1:+.1%}')
            fig = go.Figure(go.Bar(x=['Venta hoy', etiqueta_promo], y=[venta_hoy / 1e6, venta_nueva / 1e6],
                                   marker_color=['#C9CED6', COLOR[seg_sim]],
                                   text=[f'${venta_hoy / 1e6:,.2f} M', f'${venta_nueva / 1e6:,.2f} M'],
                                   textposition='outside', cliponaxis=False,
                                   hovertemplate='%{x}: $%{y:,.2f} M por trimestre<extra></extra>'))
            fig.update_yaxes(visible=False, range=[0, max(venta_hoy, venta_nueva) / 1e6 * 1.3])
            st.plotly_chart(estilo(fig, 235), config=CFG)
            st.caption(f'Venta extra del grupo por trimestre: **{(venta_nueva - venta_hoy) / 1e3:+,.0f} mil $**')
    if not g.empty:
        en_ab = (g['experimento_3x2'] != 'No participa').sum()
        nota = ('✓ Grupo estable' if seg_sim in ESTABLES else 'Grupo poco estable')
        nota += (f' · validar con prueba A/B ({en_ab:,} clientes ya asignados)' if en_ab
                 else ' · validar con un piloto antes de lanzar')
        st.markdown(f'<span class="badge">{nota}</span> <span style="font-size:.72rem;color:#888">Supuesto: '
                    f'{cfg["supuesto"]}</span>', unsafe_allow_html=True)

# ---- Fila 2: grupos | perfil | modelo ML ----
c1, c2, c3 = st.columns([1, 1.2, 1])
with c1.container(border=True, key='p2a'):
    st.markdown('#### Grupos de clientes (% clientes)', help='Clic en una barra = filtra el tablero. ✓ estable = el '
                                                              'grupo se repite año contra año más del doble de lo '
                                                              'esperado por azar.')
    dist = base['segmento'].value_counts(normalize=True).reindex(SEGMENTOS).fillna(0).sort_values()
    fig = go.Figure(go.Bar(
        x=dist.values * 100, y=[corto(s) for s in dist.index], orientation='h',
        marker=dict(color=[COLOR[s] for s in dist.index],
                    opacity=[1 if seg_activo in (None, s) else 0.35 for s in dist.index]),
        text=[f'{v:.0%}' + ('  ✓ estable' if s in ESTABLES else '') for s, v in dist.items()],
        textposition='outside', cliponaxis=False,
        hovertemplate='%{y}: %{x:.1f}% de los clientes<extra></extra>'))
    fig.update_xaxes(ticksuffix='%', range=[0, dist.max() * 100 * 1.65], showgrid=False)
    # Etiqueta de dos renglones: nombre nuevo y, abajo, la descripción (el clic sigue usando el nombre)
    fig.update_yaxes(tickvals=[corto(s) for s in dist.index],
                     ticktext=[f'<b>{corto(s)}</b><br><span style="font-size:10px;color:#888">{s}</span>'
                               for s in dist.index])
    st.plotly_chart(estilo(fig, None), height='stretch', on_select='rerun', selection_mode='points',
                    key=clave_grafica('graf_grupos'), config=CFG)

with c2.container(border=True, key='p2b'):
    st.markdown('#### Perfil de compra por grupo', help='Medianas de cada grupo. Verde = mejor que el promedio de los '
                                                         'clientes filtrados; rojo = peor. Para descuento, menos es '
                                                         'mejor para el negocio.')
    perf = base.groupby('segmento').agg(ultima=('recencia', 'median'), compras=('compras_anio', 'median'),
                                        gasto=('ticket_promedio', 'median'), desc=('descuento_medio', 'median'))
    ref = perf.join(base['segmento'].value_counts().rename('n'))
    ref = {c: (ref[c] * ref['n']).sum() / ref['n'].sum() for c in ['ultima', 'compras', 'gasto', 'desc']}

    def celda(valor, texto, referencia, mayor_es_mejor):
        dif = (valor - referencia) / referencia if referencia else 0
        clase = '' if abs(dif) < 0.05 else ('bueno' if (dif > 0) == mayor_es_mejor else 'malo')
        return f'<td class="{clase}">{texto}</td>'

    filas = ''
    for s in SEGMENTOS:
        if s not in perf.index:
            continue
        p = perf.loc[s]
        estilo_fila = '' if seg_activo in (None, s) else 'style="opacity:.4"'
        filas += (f'<tr {estilo_fila}><td><span class="dot" style="background:{COLOR[s]}"></span>{nombre_y_desc(s)}</td>'
                  + celda(p.ultima, f'{p.ultima:.0f} días', ref['ultima'], False)
                  + celda(p.compras, f'{p.compras:.0f}', ref['compras'], True)
                  + celda(p.gasto, f'${p.gasto:,.0f}', ref['gasto'], True)
                  + celda(p.desc, f'{p.desc:.0%}', ref['desc'], False) + '</tr>')
    st.markdown('<table class="tab"><tr><th>Grupo</th><th>Última compra</th><th>Compras / año</th>'
                f'<th>Gasto por compra</th><th>Descuento</th></tr>{filas}</table>', unsafe_allow_html=True)

with c3.container(border=True, key='p2c'):
    ev = sel[['hit_azar', 'hit_historial', 'hit_popularidad', 'hit_cf_items', 'hit_cf_svd', 'hit_lightgbm']].dropna()
    titulo = 'Modelo ML vs. reglas simples'
    if len(ev) >= 30 and abs(ev['hit_lightgbm'].mean() - ev['hit_popularidad'].mean()) < 0.01:
        titulo = 'Modelo ML = lo más vendido'
    st.markdown(f'#### {titulo}',
                help='Acierto = el cliente compró al menos 1 de los 3 productos recomendados en el trimestre '
                     'siguiente, en clientes que el modelo no vio. Filtrado colaborativo = "los clientes que compran X '
                     'también compran Y" (el mejor de sus dos versiones). '
                     f'Dónde sí ayuda el modelo: el {META["pct_lista"]:.0%} de clientes con mayor probabilidad compra '
                     f'{META["lift_lightgbm"]:.1f} veces más que el promedio ({META["extra_por_1000"]:+.0f} compradores '
                     'por cada 1,000 envíos contra ordenar por frecuencia).')
    if len(ev) < 30:
        st.info('Muy pocos clientes evaluados con estos filtros.')
    else:
        cf = max(['hit_cf_items', 'hit_cf_svd'], key=lambda c: ev[c].mean())
        cols = ['hit_azar', 'hit_historial', cf, 'hit_popularidad', 'hit_lightgbm']
        nombres = ['Azar', 'Historial', 'Filtrado colab.', 'Lo más vendido', 'Modelo ML']
        vals = ev[cols].mean().values * 100
        usado = {'hit_lightgbm': 'Modelo ML', 'hit_popularidad': 'Lo más vendido',
                 'hit_cf_items': 'Filtrado colab.', 'hit_cf_svd': 'Filtrado colab.'}[HIT_METODO]
        colores = ['#2F4B7C' if n == usado else ('#7E9CC8' if n in ('Lo más vendido', 'Modelo ML', 'Filtrado colab.')
                                                 else '#C9CED6') for n in nombres]
        fig = go.Figure(go.Bar(x=vals, y=nombres, orientation='h', marker_color=colores,
                               text=[f'<b>{v:.0f}</b>' for v in vals], textposition='outside', cliponaxis=False,
                               textangle=0, hovertemplate='%{y}: %{x:.1f} aciertos de cada 100<extra></extra>'))
        fig.update_yaxes(autorange='reversed')
        fig.update_xaxes(range=[0, 100], title='Aciertos de cada 100 clientes')
        st.plotly_chart(estilo(fig, None), height='stretch', config=CFG)
        st.caption(f'{len(ev):,} clientes que el modelo no vio · En uso: **{usado}** (barra oscura)')
