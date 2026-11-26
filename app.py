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
    
@app.route("/api/porCertificar/<ficha>/<int:cantidad>", methods=["GET"])
def aprendices_por_certificar(ficha, cantidad):
    codigo_ficha = parsear_ficha(ficha)
    filtro = {
        "FICHA": codigo_ficha,
        "ESTADO_APRENDIZ": "Por certificar"
    }
    proyeccion = {
        "_id": 0,
        "FICHA": 1,
        "PROGRAMA": 1,
        "NUMERO_DOCUMENTO": 1,
        "NOMBRE": 1,
        "PRIMER_APELLIDO": 1,
        "SEGUNDO_APELLIDO": 1
    }
    cursor = (
        aprendices.find(filtro, proyeccion)
        .sort([("PRIMER_APELLIDO", -1), ("SEGUNDO_APELLIDO", -1)])
        .limit(cantidad)
    )
    lista_aprendices = []
    for item in cursor:
        lista_aprendices.append({
            "FICHA": item.get("FICHA"),
            "PROGRAMA": item.get("PROGRAMA"),
            "IDENTIFICACION": item.get("NUMERO_DOCUMENTO"),
            "NOMBRE": item.get("NOMBRE"),
            "PRIMER_APELLIDO": item.get("PRIMER_APELLIDO"),
            "SEGUNDO_APELLIDO": item.get("SEGUNDO_APELLIDO")
        })
    return jsonify({"Cantidad de Aprendices por Certificar": lista_aprendices})

@app.route("/api/estadoFichaUnificacion/<programa>", methods=["GET"])
def ficha_terminada_unificacion(programa):
    nombre_programa = programa.strip()
    filtro = {
        "PROGRAMA": nombre_programa,
        "ESTADO_FICHA": "Terminada por unificación"
    }
    proyeccion = {
        "_id": 0,
        "FICHA": 1,
        "NUMERO_DOCUMENTO": 1,
        "NOMBRE": 1,
        "PRIMER_APELLIDO": 1,
        "SEGUNDO_APELLIDO": 1
    }
    resultado = []
    for doc in aprendices.find(filtro, proyeccion):
        resultado.append({
            "FICHA": doc.get("FICHA"),
            "IDENTIFICACION": doc.get("NUMERO_DOCUMENTO"),
            "NOMBRE": doc.get("NOMBRE"),
            "PRIMER_APELLIDO": doc.get("PRIMER_APELLIDO"),
            "SEGUNDO_APELLIDO": doc.get("SEGUNDO_APELLIDO")
        })
    return jsonify({
        "Programa": nombre_programa,
        "Estado_Ficha": "Terminada por unificación",
        "Aprendices": resultado
    })
    
@app.route("/api/programa/powerbi", methods=["GET"])
def listado_power_bi():
    programa_pbi = "VISUALIZACION DE DATOS USANDO POWER BI"
    proyeccion = {
        "_id": 0,
        "PROGRAMA": 1,
        "FICHA": 1,
        "NOMBRE": 1,
        "PRIMER_APELLIDO": 1,
        "SEGUNDO_APELLIDO": 1
    }
    lista_pbi = list(aprendices.find({"PROGRAMA": programa_pbi}, proyeccion))
    return jsonify({
        "Programa": programa_pbi,
        "Aprendices": lista_pbi
    })
    
@app.route("/api/programa/powerbi/certificados", methods=["GET"])
def cantidad_certificados_power_bi():
    programa_pbi = "VISUALIZACION DE DATOS USANDO POWER BI"
    cantidad = aprendices.count_documents({
        "PROGRAMA": programa_pbi,
        "ESTADO_APRENDIZ": "Certificado"
    })
    return jsonify({
        "Programa": programa_pbi,
        "Estado_Aprendiz": "Certificado",
        "CantidadAprendices": cantidad
    })
    
@app.route("/api/porEstado/<ficha>/<estado>", methods=["GET"])
def aprendices_por_estado(ficha, estado):
    codigo_ficha = parsear_ficha(ficha)
    clave_estado = quitar_tildes(estado)

    equivalencias_estado = {
        "FORMACION": "Formacion",
        "POR CERTIFICAR": "Por certificar",
        "CERTIFICADO": "Certificado",
        "RETIRO VOLUNTARIO": "Retiro voluntario",
        "TRASLADO": "Traslado",
        "APLAZADO": "Aplazado",
        "CANCELADO": "Cancelado"
    }
    estado_en_bd = equivalencias_estado.get(clave_estado, estado.strip())

    filtro = {
        "FICHA": codigo_ficha,
        "ESTADO_APRENDIZ": estado_en_bd
    }
    proyeccion = {
        "_id": 0,
        "FICHA": 1,
        "PROGRAMA": 1,
        "NOMBRE": 1,
        "PRIMER_APELLIDO": 1,
        "SEGUNDO_APELLIDO": 1
    }
    lista_estado = list(aprendices.find(filtro, proyeccion))
    return jsonify({
        "Aprendices": lista_estado,
        "Estado de los Aprendices": estado.strip(),
        "Ficha": str(ficha)
    })
    
@app.route("/api/programasComplementariaVirtual", methods=["GET"])
def programas_complementaria_virtual():
    programas = aprendices.distinct(
        "PROGRAMA",
        {"NIVEL_DE_FORMACION": "COMPLEMENTARIA VIRTUAL"}
    )
    programas_ordenados = sorted([p for p in programas if p])
    return jsonify({
        "nivel de formación": "COMPLEMENTARIA VIRTUAL",
        "programas": programas_ordenados
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=True)