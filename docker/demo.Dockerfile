FROM python:3.10-slim
WORKDIR /demo
ENV PYTHONPATH=/demo OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 STREAMLIT_BROWSER_GATHER_USAGE_STATS=false
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir streamlit==1.65.0 pandas==2.3.3 numpy==2.2.6 pyarrow==25.0.1 scipy==1.15.3 scikit-learn==1.7.2 lightgbm==4.7.0 geopandas==1.1.1 osmium && pip install --no-cache-dir --no-deps xgboost-cpu==3.2.0
ADD https://registry.npmjs.org/leaflet/-/leaflet-1.9.4.tgz /tmp/leaflet.tgz
RUN mkdir /leaflet && tar -xzf /tmp/leaflet.tgz -C /leaflet --strip-components=2 package/dist
RUN apt-get update && apt-get install -y --no-install-recommends libexpat1 && rm -rf /var/lib/apt/lists/*
CMD ["sh","-ec","python -m src.demo.addresses && exec streamlit run app/map_demo.py --server.address=0.0.0.0 --server.port=8501 --server.headless=true --server.fileWatcherType=none"]
