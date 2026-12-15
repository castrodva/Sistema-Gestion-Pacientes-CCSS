from pymongo import MongoClient

URI = "mongodb://localhost:27017/"

try:
    cliente = MongoClient(URI, serverSelectionTimeoutMS=4000)
    cliente.admin.command("ping")
    print("Conexi¢n exitosa a MongoDB.")
    print("Bases de datos actuales:", cliente.list_database_names())
except Exception as error:
    print("Fall¢ la conexi¢n:", error)
^Z

python test_conexion.py
