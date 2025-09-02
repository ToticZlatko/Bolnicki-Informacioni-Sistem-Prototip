import mysql.connector
from utils.logger import Logger

class Database():
    def __init__(self, **access_parameters):
        self._connection = None
        self._access_parameters = access_parameters
    
    def configure(self, **_access_parameters):
        self._access_parameters.configure(**_access_parameters)
    
    def connect(self):
        try:
            self._connection = mysql.connector.connect(
                host = self._access_parameters.get("host"),
                database = self._access_parameters.get("database"),
                user = self._access_parameters.get("user"),
                password = self._access_parameters.get("password")
            )
            Logger.log("Connection to database established!")
            return self
        except Exception as e:
            raise Exception(e)
    
    def disconnect(self):
        try:
            if self._connection.is_connected():
                self._connection.close()
                Logger.log("Connection to database closed.")
        except Exception as e:
            raise Exception(e)
    
    def reconnect(self):
        self.disconnect()
        self.connect()
    
    def execute_query(self, query: str):
        try:
            if "select" in query.lower():
                return self.select_data(query)
            else: #elif "insert" in query.lower() or "update" in query.lower() or "delete" in query.lower():
                self.update_data(query)
        except Exception as e:
            raise e
    
    def select_data(self, query):
        try:
            if self._connection.is_connected():
                cursor = self._connection.cursor()
                cursor.execute(query)
                record = cursor.fetchall()
                cursor.close()
                return record
            else:
                raise Exception("Error: Not connected to database, can't fetch data!")
        except Exception as e:
            raise Exception(e)

    def update_data(self, query):
        try:
            if self._connection.is_connected():
                cursor = self._connection.cursor()
                cursor.execute(query)
                cursor.close()
            else:
                raise Exception("Error: Not connected to database, can't update data!")
        except Exception as e:
            raise Exception(e)
    
    @DeprecationWarning
    def change_access_data(self, **kwargs):
        self._access_parameters.update(**kwargs)

#python -m pip install mysql-connector-python
