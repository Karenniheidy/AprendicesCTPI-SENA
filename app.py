import os
import unicodedata
from flask import Flask, jsonify
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

MONGO_URI = os.getenv("MONGO_URI")
MONGO_DB = os.getenv("MONGO_DB", "CURSOS_CTPI_2026-KAREN")
MONGO_COLLECTION = os.getenv("MONGO_COLLECTION", "APRENDICES_PASTAS")

if not MONGO_URI:
    raise ValueError("Falta MONGO_URI en el archivo .env")

cliente = MongoClient(MONGO_URI)
db = cliente[MONGO_DB]
aprendices = db[MONGO_COLLECTION]


def quitar_tildes(texto):
    texto_nfd = unicodedata.normalize("NFD", str(texto))
    return "".join(c for c in texto_nfd if unicodedata.category(c) != "Mn").strip().upper()


def parsear_ficha(valor_ficha):
    texto = str(valor_ficha).strip()
    return int(texto) if texto.isdigit() else texto


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=True)
    
@app.route("/api/cantidadAprendices", methods=["GET"])
def cantidad_aprendices():
    total = aprendices.count_documents({})
    return jsonify({"CantidadAprendices": total})

@app.route("/api/cantidadAprendices/<nivel>", methods=["GET"])
def cantidad_por_nivel(nivel):
    nivel_formacion = nivel.strip().upper()
    total = aprendices.count_documents({"NIVEL_DE_FORMACION": nivel_formacion})
    return jsonify({
        "CantidadAprendices": total,
        "Nivel de formación": nivel_formacion
    })
    
@app.route("/api/programas/<nivel>", methods=["GET"])
def programas_por_nivel(nivel):
    nivel_formacion = nivel.strip().upper()
    lista_programas = aprendices.distinct("PROGRAMA", {"NIVEL_DE_FORMACION": nivel_formacion})
    programas_limpios = sorted([p for p in lista_programas if p])
    return jsonify({
        "nivel de formación": nivel_formacion,
        "programas": programas_limpios
    })
    
@app.route("/api/certificados/<programa>", methods=["GET"])
def aprendices_certificados(programa):
    nombre_programa = programa.strip()
    filtro = {
        "PROGRAMA": nombre_programa,
        "ESTADO_APRENDIZ": "Certificado"
    }
    proyeccion = {
        "_id": 0,
        "FICHA": 1,
        "NOMBRE": 1,
        "PRIMER_APELLIDO": 1,
        "SEGUNDO_APELLIDO": 1
    }
    registros = list(aprendices.find(filtro, proyeccion))
    return jsonify({
        "Aprendices_Certificados": registros,
        "Programa": nombre_programa
    })