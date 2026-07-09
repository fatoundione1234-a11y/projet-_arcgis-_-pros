"""
Dashboard Streamlit + PostGIS - Exemple de base
=================================================

Ce script montre un workflow complet :
1. Connexion à une base PostgreSQL/PostGIS
2. Chargement de données spatiales avec GeoPandas
3. Affichage d'une carte interactive (Folium)
4. Filtres dynamiques + statistiques

Installation nécessaire :
    pip install streamlit geopandas psycopg2-binary sqlalchemy folium streamlit-folium pandas

Lancement :
    streamlit run dashboard_postgis.py
"""

import streamlit as st
import geopandas as gpd
import pandas as pd
from sqlalchemy import create_engine
import folium
from streamlit_folium import st_folium

# ---------------------------------------------------------------
# CONFIGURATION DE LA PAGE
# ---------------------------------------------------------------
st.set_page_config(
    page_title="Dashboard Spatial",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("🗺️ Dashboard de données spatiales")
st.caption("Connecté à PostGIS — exemple à adapter à tes propres tables")


# ---------------------------------------------------------------
# CONNEXION À LA BASE (mise en cache pour éviter de se reconnecter
# à chaque interaction utilisateur)
# ---------------------------------------------------------------
@st.cache_resource
def get_engine():
    # Adapte ces paramètres à ta base
    user = "postgres"
    password = "ton_mot_de_passe"
    host = "localhost"
    port = "5432"
    dbname = "ma_base_gis"
    return create_engine(f"postgresql://{user}:{password}@{host}:{port}/{dbname}")


@st.cache_data(ttl=600)  # cache 10 min, évite de re-requêter à chaque clic
def charger_donnees(_engine, table, geom_col="geom"):
    sql = f"SELECT * FROM {table}"
    gdf = gpd.read_postgis(sql, _engine, geom_col=geom_col)
    return gdf


# ---------------------------------------------------------------
# BARRE LATÉRALE : PARAMÈTRES / FILTRES
# ---------------------------------------------------------------
st.sidebar.header("Paramètres")

nom_table = st.sidebar.text_input("Nom de la table PostGIS", value="ma_table")

try:
    engine = get_engine()
    gdf = charger_donnees(engine, nom_table)
    st.sidebar.success(f"{len(gdf)} entités chargées")
except Exception as e:
    st.sidebar.error(f"Erreur de connexion : {e}")
    st.stop()

# Exemple de filtre sur une colonne catégorielle (adapte le nom de colonne)
if "categorie" in gdf.columns:
    categories = st.sidebar.multiselect(
        "Filtrer par catégorie",
        options=gdf["categorie"].unique(),
        default=gdf["categorie"].unique()
    )
    gdf = gdf[gdf["categorie"].isin(categories)]


# ---------------------------------------------------------------
# CORPS PRINCIPAL : STATISTIQUES + CARTE
# ---------------------------------------------------------------
col1, col2, col3 = st.columns(3)
col1.metric("Nombre d'entités", len(gdf))
if "categorie" in gdf.columns:
    col2.metric("Catégories distinctes", gdf["categorie"].nunique())
col3.metric("Type de géométrie", gdf.geom_type.mode()[0] if len(gdf) else "N/A")

st.subheader("Carte interactive")

if len(gdf) > 0:
    # Centre la carte sur le centroïde moyen des données
    centre = gdf.geometry.unary_union.centroid
    m = folium.Map(location=[centre.y, centre.x], zoom_start=10)

    # Ajout des géométries à la carte
    folium.GeoJson(
        gdf,
        tooltip=folium.GeoJsonTooltip(
            fields=[c for c in gdf.columns if c != gdf.geometry.name][:3]
        )
    ).add_to(m)

    st_folium(m, width=1200, height=600)
else:
    st.warning("Aucune donnée à afficher avec ces filtres.")

# ---------------------------------------------------------------
# TABLEAU DE DONNÉES (optionnel, sans la géométrie brute)
# ---------------------------------------------------------------
with st.expander("Voir les données en tableau"):
    st.dataframe(gdf.drop(columns=gdf.geometry.name))
