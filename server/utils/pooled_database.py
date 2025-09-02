from mysql.connector import PoolError, pooling
from utils.logger import Logger
#python -m pip install mysql-connector-python

class PooledDatabase():
    def __init__(self, **access_parameters):
        self._pool = None
        self._access_parameters = access_parameters
        self._pool_size = 20
        self._active_connections = []

        self._access_parameters["use_pure"] = True
        self._use_dict_cursor = True
    
    def create_pool(self, size: int = None):
        pool_size = size if size else self._pool_size
        try:
            print("Creating database connection pool...")
            self._pool = pooling.MySQLConnectionPool(
                pool_name = "test_pool",
                pool_size = pool_size,
                **self._access_parameters
            )
            Logger.log("Connection to database established!")
            return self
        except PoolError as pe:
            print(f"Error creating pool: {pe}")
            raise pe
        except Exception as e:
            print(f"Error creating pool: {e}")
            raise e
    
    def close_any_remaining_connections(self):
        for connection in self._active_connections:
            connection.close()

    @DeprecationWarning
    def execute_query(self, query: str, multi: bool = False):
        try:
            if multi:
                self._process_batch(query)
            elif "select" in query.lower():
                return self._select_data(query)
            else: 
                self._update_data(query) #delete, create, insert...
        except Exception as e:
            raise e
    
    def fetch_all(self, query: str, values: tuple = ()):
        try:
            if self._pool:
                connection = self._pool.get_connection()
                self._active_connections.append(connection)
                cursor = connection.cursor(dictionary = self._use_dict_cursor)
                cursor.execute(query, values)
                record = cursor.fetchall()
                return record
            else:
                raise Exception("Error: Connection pool hasn't been created, can't establish connection!")
        except Exception as e:
            raise e
        finally:
            cursor.close()
            connection.close()
            self._active_connections.remove(connection)

    def fetch_one(self, query: str, values: tuple = ()):
        try:
            if self._pool:
                connection = self._pool.get_connection()
                self._active_connections.append(connection)
                cursor = connection.cursor(dictionary = self._use_dict_cursor)
                cursor.execute(query, values)
                record = cursor.fetchone()
                return record
            else:
                raise Exception("Error: Connection pool hasn't been created, can't establish connection!")
        except Exception as e:
            raise e
        finally:
            cursor.close()
            connection.close()
            self._active_connections.remove(connection)

    def update_data(self, query: str, values: tuple = ()):
        try:
            if self._pool:
                connection = self._pool.get_connection()
                self._active_connections.append(connection)
                cursor = connection.cursor()
                cursor.execute(query, values)
                connection.commit()
            else:
                raise Exception("Error: Connection pool hasn't been created, can't establish connection!")
        except Exception as e:
            connection.rollback()
            raise e
        finally:
            cursor.close()
            connection.close()
            self._active_connections.remove(connection)
    
    def process_batch(self, query_value: list[tuple[str, tuple]]):
        try:
            if self._pool:
                connection = self._pool.get_connection()
                self._active_connections.append(connection)
                cursor = connection.cursor()
                for query, value in query_value:
                    cursor.execute(query, value if value else ())
                connection.commit()
        except Exception as e:
            connection.rollback()
            raise e
        finally:
            cursor.close()
            connection.close()
            self._active_connections.remove(connection)
    
    @DeprecationWarning
    def change_access_data(self, **kwargs):
        self._access_parameters.update(**kwargs)