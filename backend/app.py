from pymongo import MongoClient
from transformers import pipeline
from datetime import datetime
from flask import Flask, request, jsonify
from flask_cors import CORS
import logging
import os

# Configuración de logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class DatabaseManager:
    """Clase para manejar la conexión y operaciones con MongoDB."""
    def __init__(self, connection_string='mongodb://localhost:27017/'):
        try:
            self.client = MongoClient(connection_string, serverSelectionTimeoutMS=5000)
            self.db = self.client['elearning_db']
            self.collection = self.db['recursos_educativos']
            logger.info("Conexión a MongoDB exitosa")
        except Exception as e:
            logger.error(f"Error al conectar a MongoDB: {e}")
            raise

    def store_content(self, tema, nivel, tipo_contenido, contenido):
        """Almacena un recurso educativo en la base de datos."""
        try:
            recurso = {
                'tema': tema,
                'nivel': nivel,
                'tipo_contenido': tipo_contenido,
                'contenido': contenido,
                'fecha_creacion': datetime.now(),
                'metadata': {'personalizado': True}
            }
            result = self.collection.insert_one(recurso)
            logger.info(f"Contenido almacenado con ID: {result.inserted_id}")
            return recurso
        except Exception as e:
            logger.error(f"Error al almacenar contenido: {e}")
            return None

class ContentGenerator:
    """Clase para generar contenidos educativos usando IA generativa."""
    def __init__(self, model_name='distilgpt2'):
        try:
            self.generator = pipeline('text-generation', model=model_name)
            logger.info("Modelo de IA cargado correctamente")
        except Exception as e:
            logger.error(f"Error al cargar el modelo de IA: {e}")
            raise

    def generate_content(self, tema, nivel, tipo_contenido):
        """Genera contenido educativo basado en el tema, nivel y tipo."""
        prompts = {
            'Ejercicio': f"Genera un ejercicio de {tema} para estudiantes de nivel {nivel}, con solución.",
            'Resumen': f"Genera un resumen de 100 palabras sobre {tema} para nivel {nivel}.",
            'Cuestionario': f"Genera un cuestionario de 5 preguntas de {tema} para nivel {nivel} con opciones múltiples."
        }
        try:
            prompt = prompts.get(tipo_contenido, f"Genera contenido de {tema} para nivel {nivel}.")
            contenido = self.generator(prompt, max_length=200, num_return_sequences=1, truncation=True)[0]['generated_text']
            return contenido
        except Exception as e:
            logger.error(f"Error al generar contenido: {e}")
            return None

class ElearningAPI:
    """Clase para manejar la API REST de la plataforma."""
    def __init__(self):
        self.app = Flask(__name__)
        CORS(self.app)
        self.db_manager = DatabaseManager()
        self.content_generator = ContentGenerator()
        self._register_routes()

    def _register_routes(self):
        """Registra las rutas de la API."""
        @self.app.route('/generar', methods=['POST'])
        def generar_contenido_endpoint():
            try:
                data = request.get_json()
                tema = data.get('tema')
                nivel = data.get('nivel')
                tipo_contenido = data.get('tipo_contenido')
                if not all([tema, nivel, tipo_contenido]):
                    return jsonify({'error': 'Faltan parámetros'}), 400

                contenido = self.content_generator.generate_content(tema, nivel, tipo_contenido)
                if not contenido:
                    return jsonify({'error': 'Error al generar contenido'}), 500

                recurso = self.db_manager.store_content(tema, nivel, tipo_contenido, contenido)
                if not recurso:
                    return jsonify({'error': 'Error al almacenar contenido'}), 500

                return jsonify({
                    'tema': tema,
                    'nivel': nivel,
                    'tipo_contenido': tipo_contenido,
                    'contenido': contenido
                }), 200
            except Exception as e:
                logger.error(f"Error en /generar: {e}")
                return jsonify({'error': str(e)}), 500

    def run(self):
        """Inicia el servidor Flask."""
        self.app.run(host='0.0.0.0', port=5000, debug=True)

if __name__ == '__main__':
    api = ElearningAPI()
    api.run()