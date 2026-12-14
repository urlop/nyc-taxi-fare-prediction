## Docker (arquitectura general del proyecto)

La configuración de Docker está planteada para soportar distintos modelos del proyecto (como redes neuronales y modelos tabulares/árboles) junto con los servicios de **backend** y **frontend**, manteniendo la persistencia de código, artefactos y datos permitidos en el repositorio.

### 1. Qué tener en cuenta en la configuración de contenedores
* **Soporte multi-modelo:** La imagen base debe instalar las dependencias compartidas del proyecto (`requirements.txt`, incluyendo librerías de ML/DL como `scikit-learn`, `xgboost`, `lightgbm` y `tensorflow`) y montar o cargar los artefactos/modelos guardados (por ejemplo en `/models`) sin depender de un único experimento.
* **Servicios desacoplados (Backend, Frontend y Modelos/Jupyter):** Planifica puertos y comunicación entre servicios:
  * **Backend (API / inferencia):** expone endpoints para consultar predicciones o servir los modelos cargados.
  * **Frontend (interfaz web / cliente):** consume los servicios del backend y se expone en su propio puerto.
  * **Entorno de experimentación / entrenamiento (opcional):** para ejecutar *notebooks* o entrenamientos puntuales con acceso a `notebooks/`, `src/` y `data/images/`.
* **Red compartida y variables de entorno:** Cuando corran varios contenedores (p. ej., `backend` + `frontend`), usa una red de Docker común y pásales configuración (URLs de API, puertos, rutas de modelos) mediante variables de entorno o archivos `.env` (manteniendo `.env` fuera de Git).
* **Volúmenes y persistencia:** Monta carpetas de trabajo (`notebooks/`, `src/`, `data/images/`, `models/`) para conservar cambios, gráficas y pesos entrenados, evitando versionar o subir archivos pesados de datos crudos/procesados.

### 2. Comandos base (contenedor individual)
Ajusta el nombre de la imagen, la ruta del `Dockerfile` y los puertos según la definición final de tus servicios:

```bash
# 1. Construir la imagen general desde la raíz del proyecto
docker build -t nyc-taxi-platform .

# 2. Ejecutar el contenedor exponiendo puertos (ej. backend/API y frontend/notebook)
docker run --rm \
  -p 8000:8000 \
  -p 8888:8888 \
  -v "$(pwd)":/app \
  --name nyc-taxi-app \
  nyc-taxi-platform