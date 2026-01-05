FROM python:3.11-slim

WORKDIR /app

#COPY . /test
#RUN ls -l /test

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY streamlit ./streamlit/
COPY db ./db/
RUN rm -r ./streamlit/.streamlit

EXPOSE 8501

HEALTHCHECK CMD curl --fail http://localhost:8501/_stcore/health

WORKDIR /app/streamlit

CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0", "--ui.hideTopBar=true", "--client.toolbarMode=viewer", "--theme.base=light"]