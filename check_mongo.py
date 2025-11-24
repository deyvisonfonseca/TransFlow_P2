from pymongo import MongoClient
client = MongoClient('mongodb://mongo:27017')
db = client['transflow']
corridas = list(db.corridas.find())
print(f"Total corridas: {len(corridas)}")
for doc in corridas:
    id_c = doc.get('id_corrida', 'N/A')
    status = doc.get('status', 'N/A')
    motorista = doc.get('motorista', {}).get('nome', 'N/A')
    print(f"ID: {id_c}, Status: {status}, Motorista: {motorista}")
