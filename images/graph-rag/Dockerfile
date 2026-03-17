FROM python:3.10-slim

# ワークディレクトリパスを指定
WORKDIR /app

# UVをインストールに必要なライブラリをインストール
RUN apt-get update -y \
  && apt-get install -y curl ca-certificates \
  && apt-get -y clean all

# UVのインストール
ADD https://astral.sh/uv/install.sh /uv-installer.sh
RUN sh /uv-installer.sh && rm /uv-installer.sh

# UVを使用するに必要なパスを通す
ENV PATH="/root/.local/bin:$PATH"

# プロジェクトの主要ファイルをコンテナにコピー
COPY uv.lock pyproject.toml /app/

# UV用環境変数の設定
ENV UV_SYSTEM_PYTHON=true \ 
  UV_COMPILE_BYTCODE=1 \
  UV_CAHE_DIR=/root/.cache/uv \
  UV_LINK_MODE=copy

# アプリソースコードをコピー
COPY ./graph-rag /app

# アプリが使うパッケージをインストール
RUN uv export --frozen --no-dev --format requirements-txt > requirements.txt \ 
  && uv pip install -r requirements.txt