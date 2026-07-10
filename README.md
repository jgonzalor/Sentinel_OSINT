# Sentinel OSINT App v2

Suite independiente en Streamlit para herramientas OSINT guiadas, Sentinel CelName, casos, bitácora, hashes, EXIF e IOC.

## Inicio

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## Conector opcional de telefonía

Crea `.streamlit/secrets.toml`:

```toml
RAPIDAPI_KEY = "TU_CLAVE"
PHONE_API_URL = "URL_DEL_ENDPOINT_AUTORIZADO"
PHONE_API_HOST = "HOST_DE_RAPIDAPI"
```

La app no incluye claves ajenas ni automatiza scraping de Truecaller. La consulta de Truecaller se abre en su servicio web y la API opcional se configura por el propietario de la instalación.

## Módulos

- Dashboard
- 25 herramientas con instructivo integrado
- Sentinel CelName
- Gestión de casos
- Bitácora
- Hashes
- EXIF
- Evaluación local de contraseña
- Normalización de IOC
