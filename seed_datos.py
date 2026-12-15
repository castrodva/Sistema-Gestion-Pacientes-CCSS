from datetime import datetime
from pymongo import MongoClient

MONGO_URI = "mongodb://localhost:27017/"
DB_NAME = "ccss_pacientes_nosql"

client = MongoClient(MONGO_URI)
db = client[DB_NAME]

colecciones = [
    "hospitales", "pacientes", "profesionales", "usuarios_acceso",
    "consultas", "eventos_clinicos", "resultados_lab", "prescripciones",
    "procedimientos", "estudios_imagen", "auditoria_accesos", "reportes_generados"
]
for c in colecciones:
    db[c].delete_many({})

hosp_id = db["hospitales"].insert_one({
    "codigo_centro": "HOSP-001",
    "nombre": "Hospital San Juan de Dios",
    "tipo": "hospital",
    "ubicacion": {"provincia": "San José", "canton": "San José", "distrito": "Hospital"},
    "contacto": {"telefono": "2547-8000", "correo": "hsjd@ccss.sa.cr"},
    "estado": "activo"
}).inserted_id

pac_id = db["pacientes"].insert_one({
    "identificacion": "ENC_109870654",
    "nombre": {"nombres": "Carlos Alberto", "apellidos": "Mora Solís"},
    "fecha_nacimiento": datetime(1988, 5, 14),
    "sexo_registrado": "M",
    "contacto": {"telefono": "8811-2233", "direccion": "Pavas, San José"},
    "contacto_emergencia": {"nombre": "Laura Solís", "telefono": "8899-4455"},
    "alergias": [{"sustancia": "Penicilina", "reaccion": "Urticaria"}],
    "fecha_registro": datetime.now()
}).inserted_id

prof_id = db["profesionales"].insert_one({
    "codigo_profesional": "MED-4521",
    "nombre": {"nombres": "Dra. Sofía", "apellidos": "Vargas Méndez"},
    "especialidad": "Medicina Interna",
    "hospital_ids": [hosp_id],
    "estado": "activo"
}).inserted_id

usr_id = db["usuarios_acceso"].insert_one({
    "profesional_id": prof_id,
    "nombre_usuario": "svargas",
    "password_hash": "sha256$9f86d081884c7d659a2feaa0c55ad015",
    "rol": "medico",
    "permisos": ["leer_paciente", "crear_consulta", "emitir_receta"],
    "activo": True,
    "ultimo_acceso": datetime.now()
}).inserted_id

cons_id = db["consultas"].insert_one({
    "paciente_id": pac_id,
    "hospital_id": hosp_id,
    "profesional_id": prof_id,
    "fecha_hora": datetime.now(),
    "tipo": "externa",
    "motivo": "Control de presión arterial y cefalea",
    "signos_vitales": {"presion": "135/85", "pulso": 78, "temp": 36.7},
    "diagnosticos": [{"codigo": "I10", "descripcion": "Hipertensión esencial"}],
    "notas_clinicas": "Paciente estable, se solicita perfil lipídico.",
    "estado": "abierta"
}).inserted_id

db["eventos_clinicos"].insert_one({
    "paciente_id": pac_id,
    "consulta_id": cons_id,
    "hospital_id": hosp_id,
    "tipo": "ingreso",
    "fecha_hora": datetime.now(),
    "detalle": {"servicio": "Consulta Externa", "observacion": "Ingreso registrado"},
    "profesional_id": prof_id
})

db["resultados_lab"].insert_one({
    "consulta_id": cons_id,
    "paciente_id": pac_id,
    "hospital_id": hosp_id,
    "fecha_solicitud": datetime.now(),
    "fecha_resultado": None,
    "estado": "pendiente",
    "pruebas": [{"codigo": "GLU", "nombre": "Glucosa en ayunas", "valor": 94, "unidad": "mg/dL", "rango": "70-100"}],
    "observaciones": "Muestra tomada en ayunas"
})

db["prescripciones"].insert_one({
    "consulta_id": cons_id,
    "paciente_id": pac_id,
    "profesional_id": prof_id,
    "fecha_emision": datetime.now(),
    "medicamentos": [{"codigo": "ENAL-10", "nombre": "Enalapril", "dosis": "10 mg", "via": "oral", "frecuencia": "cada 12h", "duracion_dias": 30}],
    "indicaciones": "Tomar con agua después de alimentos",
    "estado": "activa"
})

db["procedimientos"].insert_one({
    "consulta_id": cons_id,
    "paciente_id": pac_id,
    "hospital_id": hosp_id,
    "responsable_id": prof_id,
    "tipo": "Electrocardiograma de reposo",
    "fecha_programada": datetime.now(),
    "fecha_realizada": None,
    "estado": "programado",
    "observaciones": "Valoración cardiovascular preventiva"
})

db["estudios_imagen"].insert_one({
    "consulta_id": cons_id,
    "paciente_id": pac_id,
    "hospital_id": hosp_id,
    "tipo": "RX",
    "fecha_estudio": datetime.now(),
    "archivo": {"uri_segura": "s3://ccss-imagenes/rx_001.dcm", "formato": "DICOM", "hash_sha256": "abc123def456"},
    "informe": "Campos pulmonares sin alteraciones agudas",
    "estado": "completado"
})

db["auditoria_accesos"].insert_one({
    "usuario_id": usr_id,
    "paciente_id": pac_id,
    "fecha_hora": datetime.now(),
    "accion": "alta",
    "recurso": "consultas",
    "recurso_id": cons_id,
    "resultado": "permitido",
    "origen": {"ip": "192.168.1.10", "sistema": "seed_inicial"}
})

db["reportes_generados"].insert_one({
    "solicitante_id": usr_id,
    "tipo": "atenciones",
    "filtros": {"hospital_id": hosp_id, "desde": "2026-10-01", "hasta": "2026-12-15"},
    "generado_en": datetime.now(),
    "resumen": {"total": 1, "indicadores": "100% consulta externa"},
    "archivo_ref": "reporte_inicial.json",
    "estado": "generado"
})

print("Base de datos poblada correctamente con las 12 colecciones.")
print("ID Hospital:", hosp_id)
print("ID Paciente:", pac_id)
print("ID Profesional:", prof_id)
print("ID Consulta:", cons_id)
