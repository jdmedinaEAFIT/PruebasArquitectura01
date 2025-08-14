# task_manager.py
import sqlite3
from datetime import datetime
from abc import ABC, abstractmethod
import logging

# Configuración de logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Principio S: Single Responsibility Principle
# Clase para manejar la conexión a la base de datos
class DatabaseConnection:
    def __init__(self, db_name="tasks.db"):
        self.db_name = db_name
        self.connection = None

    def connect(self):
        try:
            self.connection = sqlite3.connect(self.db_name)
            logging.info("Conexión a la base de datos establecida.")
            return self.connection
        except sqlite3.Error as e:
            logging.error(f"Error al conectar a la base de datos: {e}")
            raise

    def close(self):
        if self.connection:
            self.connection.close()
            logging.info("Conexión a la base de datos cerrada.")

# Principio O: Open/Closed Principle
# Interfaz para repositorios
class TaskRepository(ABC):
    @abstractmethod
    def save(self, task):
        pass

    @abstractmethod
    def get_by_id(self, task_id):
        pass

    @abstractmethod
    def get_all(self):
        pass

    @abstractmethod
    def update(self, task):
        pass

    @abstractmethod
    def delete(self, task_id):
        pass

# Principio L: Liskov Substitution Principle
# Implementación concreta del repositorio
class SQLiteTaskRepository(TaskRepository):
    def __init__(self, db_connection):
        self.db_connection = db_connection
        self.create_table()

    def create_table(self):
        with self.db_connection.connect() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    description TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    completed BOOLEAN NOT NULL
                )
            """)
            conn.commit()
            logging.info("Tabla de tareas creada o verificada.")

    def save(self, task):
        with self.db_connection.connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO tasks (description, created_at, completed) VALUES (?, ?, ?)",
                (task.description, task.created_at, task.completed)
            )
            conn.commit()
            task.id = cursor.lastrowid
            logging.info(f"Tarea guardada: {task.description}")
            return task

    def get_by_id(self, task_id):
        with self.db_connection.connect() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, description, created_at, completed FROM tasks WHERE id = ?", (task_id,))
            result = cursor.fetchone()
            if result:
                return Task(result[0], result[1], result[2], result[3])
            return None

    def get_all(self):
        with self.db_connection.connect() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, description, created_at, completed FROM tasks")
            return [Task(row[0], row[1], row[2], row[3]) for row in cursor.fetchall()]

    def update(self, task):
        with self.db_connection.connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE tasks SET description = ?, completed = ? WHERE id = ?",
                (task.description, task.completed, task.id)
            )
            conn.commit()
            logging.info(f"Tarea actualizada: {task.description}")

    def delete(self, task_id):
        with self.db_connection.connect() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
            conn.commit()
            logging.info(f"Tarea eliminada: ID {task_id}")

# Principio I: Interface Segregation Principle
# Clase Task solo expone los métodos necesarios
class Task:
    def __init__(self, id=None, description="", created_at=None, completed=False):
        self.id = id
        self.description = description
        self.created_at = created_at or datetime.now().isoformat()
        self.completed = completed

    def mark_as_completed(self):
        self.completed = True

    def __str__(self):
        return f"Task(id={self.id}, description={self.description}, completed={self.completed})"

# Principio D: Dependency Inversion Principle
# Clase de servicio que depende de abstracciones
class TaskService:
    def __init__(self, repository: TaskRepository):
        self.repository = repository

    def create_task(self, description):
        task = Task(description=description)
        return self.repository.save(task)

    def get_task(self, task_id):
        return self.repository.get_by_id(task_id)

    def get_all_tasks(self):
        return self.repository.get_all()

    def update_task(self, task_id, description=None, completed=None):
        task = self.repository.get_by_id(task_id)
        if task:
            if description:
                task.description = description
            if completed is not None:
                task.completed = completed
            self.repository.update(task)
            return task
        return None

    def delete_task(self, task_id):
        self.repository.delete(task_id)

# Uso de la aplicación
def main():
    db_connection = DatabaseConnection()
    repository = SQLiteTaskRepository(db_connection)
    service = TaskService(repository)

    # Crear tareas
    task1 = service.create_task("Hacer la compra")
    task2 = service.create_task("Estudiar Python")

    # Listar tareas
    print("Tareas actuales:")
    for task in service.get_all_tasks():
        print(task)

    # Actualizar una tarea
    service.update_task(task1.id, description="Hacer la compra urgente", completed=True)

    # Mostrar tarea actualizada
    print("\nTarea actualizada:")
    print(service.get_task(task1.id))

    # Eliminar una tarea
    service.delete_task(task2.id)

    # Listar tareas después de eliminar
    print("\nTareas después de eliminar:")
    for task in service.get_all_tasks():
        print(task)

    db_connection.close()

if __name__ == "__main__":
    main()
