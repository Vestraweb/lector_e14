import streamlit as st
import pandas as pd
from pathlib import Path

# Configuración de página
st.set_page_config(
    page_title="Lector E14 - Auditoría",
    page_icon="📋",
    layout="wide"
)

# Estilos CSS opcionales
st.markdown("""
<style>
    .metric-card {
        background-color: #f0f2f6; 
        padding: 20px; 
        border-radius: 10px; 
        text-align: center;
    }
    .error-card {
        background-color: #ffe6e6; 
        padding: 20px; 
        border-radius: 10px; 
        text-align: center;
        color: #cc0000;
    }
</style>
""", unsafe_allow_html=True)

st.title("📊 Dashboard de Auditoría - Fomularios E-14")
st.markdown("Sistema local de lectura, extracción y validación matemática.")

# Cargar Datos
def load_data():
    base_dir = Path(__file__).parent.parent
    csv_path = base_dir / "output" / "resultados_e14.csv"
    if csv_path.exists():
        return pd.read_csv(csv_path)
    return pd.DataFrame()

df = load_data()

if df.empty:
    st.warning("No se encontraron resultados en `output/resultados_e14.csv`. Por favor, ejecuta el pipeline (`src/main.py`) primero.")
else:
    # Sidebar Filtros
    st.sidebar.header("Filtros")
    
    # Manejar nulos para filtros
    df.fillna("Desconocido", inplace=True)
    
    # Asegurar que las columnas existan
    cols_necesarias = ['departamento', 'municipio', 'zona', 'puesto', 'mesa']
    for c in cols_necesarias:
        if c not in df.columns:
            df[c] = "N/A"
            
    departamentos = ["Todos"] + list(df['departamento'].unique())
    sel_dep = st.sidebar.selectbox("Departamento", departamentos)
    
    muni_filtered = df if sel_dep == "Todos" else df[df['departamento'] == sel_dep]
    municipios = ["Todos"] + list(muni_filtered['municipio'].unique())
    sel_mun = st.sidebar.selectbox("Municipio", municipios)
    
    zona_filtered = muni_filtered if sel_mun == "Todos" else muni_filtered[muni_filtered['municipio'] == sel_mun]
    zonas = ["Todos"] + list(zona_filtered['zona'].unique())
    sel_zon = st.sidebar.selectbox("Zona", zonas)
    
    puesto_filtered = zona_filtered if sel_zon == "Todos" else zona_filtered[zona_filtered['zona'] == sel_zon]
    puestos = ["Todos"] + list(puesto_filtered['puesto'].unique())
    sel_pue = st.sidebar.selectbox("Puesto", puestos)
    
    # Aplicar filtros
    filtered_df = df.copy()
    if sel_dep != "Todos": filtered_df = filtered_df[filtered_df['departamento'] == sel_dep]
    if sel_mun != "Todos": filtered_df = filtered_df[filtered_df['municipio'] == sel_mun]
    if sel_zon != "Todos": filtered_df = filtered_df[filtered_df['zona'] == str(sel_zon)]
    if sel_pue != "Todos": filtered_df = filtered_df[filtered_df['puesto'] == str(sel_pue)]
    
    # Kpis
    st.header("Resumen del Escrutinio por Agrupación Política")
    col1, col2, col3 = st.columns(3)
    
    total_registros = len(filtered_df)
    errores_aritmeticos = len(filtered_df[filtered_df['estado_validacion'] == 'ERROR_ARITMETICO_PARTIDO'])
    exceso_votos = len(filtered_df[filtered_df['estado_validacion'] == 'EXCESO_DE_VOTOS'])
    total_errores = errores_aritmeticos + exceso_votos
    
    with col1:
        st.markdown(f'<div class="metric-card"><h3>📄 Registros Procesados</h3><h1>{total_registros}</h1></div>', unsafe_allow_html=True)
    with col2:
        st.markdown(f'<div class="metric-card"><h3>✅ Registros OK</h3><h1>{total_registros - total_errores}</h1></div>', unsafe_allow_html=True)
    with col3:
        st.markdown(f'<div class="error-card"><h3>⚠️ Registros con Errores</h3><h1>{total_errores}</h1></div>', unsafe_allow_html=True)
        
    st.divider()

    # Visualización de Anomalías
    st.header("🚨 Listado de Anomalías Detectadas")
    
    df_errores = filtered_df[filtered_df['estado_validacion'] != 'OK']
    
    if df_errores.empty:
        st.success("No se detectaron anomalías matemáticas en la selección actual.")
    else:
        # Pestañas para dividir los errores
        tab1, tab2 = st.tabs(["Errores Aritméticos", "Exceso de Votos"])
        
        with tab1:
            df_aritmetico = df_errores[df_errores['estado_validacion'] == 'ERROR_ARITMETICO']
            st.dataframe(
                df_aritmetico[['archivo_pdf', 'departamento', 'municipio', 'zona', 'puesto', 'mesa', 'total_votos', 'total_sufragantes']], 
                use_container_width=True
            )
            
        with tab2:
            df_exceso = df_errores[df_errores['estado_validacion'] == 'EXCESO_DE_VOTOS']
            st.dataframe(
                df_exceso[['archivo_pdf', 'departamento', 'municipio', 'zona', 'puesto', 'mesa', 'total_votos', 'total_sufragantes']],
                use_container_width=True
            )
            
    # Visor de Verificación OCR
    st.divider()
    st.header("🔍 Verificación Manual (Auditoría OCR)")
    st.markdown("Selecciona una mesa procesada para comparar la imagen extraída con los datos reconocidos.")
    
    if not filtered_df.empty:
        # Requerimos que exista archivo_imagen
        if 'archivo_imagen' in filtered_df.columns:
            opciones = filtered_df.apply(lambda row: f"{row['archivo_imagen']} (Mesa {row['mesa']})", axis=1).tolist()
            seleccion = st.selectbox("Seleccionar Imagen Escaneada", opciones)
            
            if seleccion:
                idx = opciones.index(seleccion)
                row_data = filtered_df.iloc[idx]
                img_name = row_data['archivo_imagen']
                
                base_dir = Path(__file__).parent.parent
                img_path = base_dir / "data" / "images" / img_name
                
                col_img, col_data = st.columns([1.5, 1])
                
                with col_img:
                    st.subheader("Imagen del Documento")
                    if img_path.exists():
                        st.image(str(img_path), use_container_width=True)
                    else:
                        st.error(f"Imagen no encontrada en disco: {img_path}")
                        
                with col_data:
                    st.subheader("Datos Extraídos (JSON)")
                    st.json({
                        "Partido": str(row_data.get('nombre_partido', '')),
                        "Votos Lista": int(row_data.get('votos_lista', 0)) if pd.notna(row_data.get('votos_lista')) else 0,
                        "Votos Candidatos (Desglose)": str(row_data.get('votos_candidatos', '')),
                        "Total Agrupación (Impreso)": int(row_data.get('total_partido', 0)) if pd.notna(row_data.get('total_partido')) else 0,
                        "-------------------": "-------------------",
                        "Departamento": str(row_data.get('departamento', '')),
                        "Municipio": str(row_data.get('municipio', '')),
                        "Zona": str(row_data.get('zona', '')),
                        "Puesto": str(row_data.get('puesto', '')),
                        "Mesa": str(row_data.get('mesa', '')),
                        "Votos Blanco MESA": int(row_data.get('votos_blanco', 0)) if pd.notna(row_data.get('votos_blanco')) else 0,
                        "Votos Nulos MESA": int(row_data.get('votos_nulos', 0)) if pd.notna(row_data.get('votos_nulos')) else 0,
                        "Votos No Marcados MESA": int(row_data.get('votos_no_marcados', 0)) if pd.notna(row_data.get('votos_no_marcados')) else 0,
                        "Total Votos MESA (Suma)": int(row_data.get('total_votos', 0)) if pd.notna(row_data.get('total_votos')) else 0,
                        "Total Sufragantes MESA": int(row_data.get('total_sufragantes', 0)) if pd.notna(row_data.get('total_sufragantes')) else 0,
                        "Estado Validación": str(row_data.get('estado_validacion', ''))
                    })
        else:
            st.warning("El dataset actual no contiene la columna 'archivo_imagen'. Por favor, re-ejecuta `src/main.py` para incluirla.")
