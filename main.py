from fastapi import FastAPI
import psycopg2

app = FastAPI()

conn = psycopg2.connect(
    dbname="resto_db",
    user="postgres",
    password="anjaymabar06",
    host="localhost",
    port="5432"
)

@app.get("/")
def home():
    return {"message": "API Resto berjalan"}
