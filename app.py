import hashlib, json, re, sqlite3
from pathlib import Path
from urllib.parse import quote_plus
import pandas as pd
import requests
import streamlit as st
from PIL import Image, ExifTags

from core.db import init_db, add_case, cases, log, add_phone_label, connect
from core.phone_utils import analyze_phone
from core.tools_catalog import TOOLS

st.set_page_config(page_title="Sentinel OSINT App", page_icon="🛡️", layout="wide")
init_db()

st.markdown("""<style>
.block-container{padding-top:1.2rem}.hero{padding:1.2rem 1.4rem;border-radius:18px;
background:linear-gradient(135deg,#10233e,#07111f);border:1px solid #29415f;margin-bottom:1rem}
.card{padding:1rem;border:1px solid rgba(150,170,190,.25);border-radius:15px;margin-bottom:.8rem}
.muted{opacity:.72;font-size:.88rem}
</style>""", unsafe_allow_html=True)
st.markdown("<div class='hero'><h1>🛡️ Sentinel OSINT App v2</h1><p>Investigación autorizada, telefonía, metadatos, IOC, casos y documentación operativa.</p></div>", unsafe_allow_html=True)

case_rows = cases()
case_options = {"Sin caso": None} | {f"#{r[0]} · {r[1]}": r[0] for r in case_rows}

with st.sidebar:
    page = st.radio("Módulos", ["Dashboard","Herramientas guiadas","Sentinel CelName","Utilidades locales","Gestión de casos","Bitácora"])
    selected_case_label = st.selectbox("Caso activo", list(case_options))
    selected_case = case_options[selected_case_label]
    st.caption("Solo para fuentes públicas, datos propios, consentidos o investigaciones legalmente autorizadas.")

if page == "Dashboard":
    c1,c2,c3,c4=st.columns(4)
    c1.metric("Herramientas",len(TOOLS))
    c2.metric("Categorías",len(set(x["category"] for x in TOOLS)))
    c3.metric("Casos",len(case_rows))
    with connect() as con:
        acts=con.execute("SELECT COUNT(*) FROM activities").fetchone()[0]
    c4.metric("Actividades",acts)
    st.subheader("Flujo sugerido")
    st.write("1. Crea o selecciona un caso. 2. Normaliza el objetivo. 3. Usa primero utilidades locales. 4. Consulta fuentes externas mínimas. 5. Registra hallazgos y limitaciones.")

elif page == "Herramientas guiadas":
    q=st.text_input("Buscar herramienta o finalidad")
    cats=["Todas"]+sorted(set(x["category"] for x in TOOLS))
    cat=st.selectbox("Categoría",cats)
    filtered=[x for x in TOOLS if (cat=="Todas" or x["category"]==cat) and (not q or q.lower() in json.dumps(x,ensure_ascii=False).lower())]
    for t in filtered:
        with st.expander(f"{t['name']} · {t['category']} · Riesgo {t['risk']}"):
            st.write(t["summary"])
            st.markdown(f"**Cuándo usarla:** {t['when']}")
            st.markdown("**Procedimiento:**")
            for i,s in enumerate(t["steps"],1): st.write(f"{i}. {s}")
            st.warning("Limitaciones: "+t["limits"])
            c1,c2=st.columns([1,2])
            c1.link_button("Abrir herramienta ↗",t["url"],use_container_width=True)
            notes=c2.text_input("Nota para bitácora",key="note_"+t["name"])
            if st.button("Registrar uso",key="log_"+t["name"]):
                log(selected_case,"Herramientas",t["name"],t["url"],"Consulta iniciada",notes)
                st.success("Registrado")

elif page == "Sentinel CelName":
    st.subheader("📱 Sentinel CelName")
    st.caption("Normaliza y valida números localmente; organiza etiquetas y accesos a fuentes externas.")
    c1,c2=st.columns([2,1])
    raw=c1.text_input("Número telefónico",placeholder="+52 668 123 4567")
    region=c2.selectbox("Región predeterminada",["MX","US","ES","AR","CO","CL","PE","BR"])
    if raw:
        try:
            info=analyze_phone(raw,region)
            st.dataframe(pd.DataFrame([{"Campo":k,"Valor":v} for k,v in info.items()]),hide_index=True,use_container_width=True)
            e164=info["E.164"]
            st.markdown("#### Fuentes de consulta")
            a,b,c,d=st.columns(4)
            a.link_button("Truecaller web",f"https://www.truecaller.com/reverse-phone-number-lookup?phoneNumber={quote_plus(e164)}",use_container_width=True)
            b.link_button("Epieos","https://epieos.com/",use_container_width=True)
            c.link_button("Google exacto",f"https://www.google.com/search?q={quote_plus(chr(34)+e164+chr(34))}",use_container_width=True)
            d.link_button("WhatsApp directo",f"https://wa.me/{re.sub(r'\\D','',e164)}",use_container_width=True)
            st.info("La consulta web de Truecaller puede requerir inicio de sesión. Su SDK oficial está orientado principalmente a verificación del propio usuario; no se incluyen métodos de scraping ni credenciales ajenas.")
            with st.expander("Agregar etiqueta verificada manualmente"):
                label=st.text_input("Etiqueta o nombre observado")
                source=st.selectbox("Fuente",["Truecaller web","Epieos","Documento oficial","Directorio institucional","Fuente abierta","Otra"])
                confidence=st.selectbox("Confianza",["Baja","Media","Alta"])
                notes=st.text_area("Observaciones y corroboración")
                if st.button("Guardar etiqueta") and label:
                    add_phone_label(e164,label,source,confidence,selected_case)
                    log(selected_case,"CelName","Etiqueta agregada",e164,label,notes)
                    st.success("Etiqueta guardada")
            with st.expander("Conector opcional Phone Number Analyzer / RapidAPI"):
                st.write("Configura en `.streamlit/secrets.toml`: `RAPIDAPI_KEY`, `PHONE_API_URL` y `PHONE_API_HOST`.")
                if st.button("Consultar API configurada"):
                    key=st.secrets.get("RAPIDAPI_KEY","")
                    url=st.secrets.get("PHONE_API_URL","")
                    host=st.secrets.get("PHONE_API_HOST","")
                    if not (key and url and host):
                        st.error("Falta configurar el conector.")
                    else:
                        try:
                            r=requests.get(url,headers={"X-RapidAPI-Key":key,"X-RapidAPI-Host":host},
                                           params={"phone":e164},timeout=20)
                            r.raise_for_status()
                            data=r.json()
                            st.json(data)
                            log(selected_case,"CelName","Consulta API",e164,json.dumps(data,ensure_ascii=False)[:2000],"")
                        except Exception as exc:
                            st.error(f"Error del conector: {exc}")
        except Exception as exc:
            st.error(f"Número no interpretable: {exc}")
    with connect() as con:
        labels=pd.read_sql_query("SELECT phone_e164,label,source,confidence,case_id,created_at FROM phone_labels ORDER BY id DESC",con)
    if not labels.empty:
        st.subheader("Etiquetas registradas")
        st.dataframe(labels,hide_index=True,use_container_width=True)
        st.download_button("Exportar etiquetas",labels.to_csv(index=False).encode("utf-8-sig"),"celname_etiquetas.csv","text/csv")

elif page == "Utilidades locales":
    tabs=st.tabs(["Hashes","EXIF","Contraseña","IOC"])
    with tabs[0]:
        f=st.file_uploader("Archivo",key="hash")
        if f:
            b=f.getvalue()
            data={"Archivo":f.name,"Bytes":len(b),"MD5":hashlib.md5(b).hexdigest(),"SHA-1":hashlib.sha1(b).hexdigest(),"SHA-256":hashlib.sha256(b).hexdigest()}
            st.json(data)
            if st.button("Registrar hashes"): log(selected_case,"Hashes","Cálculo local",f.name,data["SHA-256"],"")
    with tabs[1]:
        f=st.file_uploader("Imagen",type=["jpg","jpeg","tif","tiff"],key="exif")
        if f:
            try:
                im=Image.open(f); ex=im.getexif()
                rows=[{"Campo":ExifTags.TAGS.get(k,str(k)),"Valor":str(v)} for k,v in ex.items()]
                c1,c2=st.columns([1,2]); c1.image(im,use_container_width=True); c2.dataframe(rows,hide_index=True,use_container_width=True)
            except Exception as exc: st.error(str(exc))
    with tabs[2]:
        p=st.text_input("Contraseña ficticia para evaluar",type="password")
        if p:
            checks={"12+ caracteres":len(p)>=12,"Mayúscula":bool(re.search(r"[A-Z]",p)),"Minúscula":bool(re.search(r"[a-z]",p)),"Número":bool(re.search(r"\\d",p)),"Símbolo":bool(re.search(r"[^A-Za-z0-9]",p))}
            st.progress(sum(checks.values())/len(checks)); st.dataframe([{"Criterio":k,"Cumple":v} for k,v in checks.items()],hide_index=True)
    with tabs[3]:
        raw=st.text_area("IOC, uno por línea")
        rows=[]
        for value in filter(None,(x.strip() for x in raw.splitlines())):
            typ="URL" if value.startswith(("http://","https://")) else "IPv4" if re.fullmatch(r"(?:\\d{1,3}\\.){3}\\d{1,3}",value) else "SHA-256" if re.fullmatch(r"[a-fA-F0-9]{64}",value) else "SHA-1" if re.fullmatch(r"[a-fA-F0-9]{40}",value) else "MD5" if re.fullmatch(r"[a-fA-F0-9]{32}",value) else "Dominio/otro"
            rows.append({"Indicador":value,"Tipo":typ})
        if rows: st.dataframe(rows,hide_index=True,use_container_width=True)

elif page == "Gestión de casos":
    with st.form("case"):
        name=st.text_input("Nombre del caso")
        ref=st.text_input("Referencia / carpeta")
        desc=st.text_area("Descripción y alcance")
        ok=st.form_submit_button("Crear caso")
        if ok and name:
            add_case(name,ref,desc); st.success("Caso creado"); st.rerun()
    if case_rows:
        st.dataframe(pd.DataFrame(case_rows,columns=["ID","Caso","Referencia","Estado","Creado"]),hide_index=True,use_container_width=True)

else:
    with connect() as con:
        df=pd.read_sql_query("SELECT * FROM activities ORDER BY id DESC",con)
    st.dataframe(df,hide_index=True,use_container_width=True)
    if not df.empty:
        st.download_button("Exportar CSV",df.to_csv(index=False).encode("utf-8-sig"),"sentinel_bitacora.csv","text/csv")
