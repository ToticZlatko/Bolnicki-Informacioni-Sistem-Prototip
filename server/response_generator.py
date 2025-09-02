from utils.protocol import *
from functools import wraps

from utils.logger import Logger
from models.account_model import AccountModel
from models.patient_model import PatientModel
from models.appointment_model import AppointmentModel

class MethodRegistry():
    def __init__(self):
        self._registry = {}
    
    def register(self, id: str):
        def decorator(func):
            self._registry[id] = func
            return func
        return decorator
    
    def call(self, instance, id, data):
        if id not in self._registry: raise ValueError(f"No method with id '{id}'")
        method = self._registry[id]
        return method(instance, data)


RESPONSE_REGISTRY = MethodRegistry()
class ResponseGenerator():
    def __init__(self, request_handler, server):
        self._request_handler = request_handler
        self._server = server
    
    @staticmethod
    def error(response_name: str, message: str):
        return ServerResponse("error", RESPONSE_TYPES.FAILURE, {'message': message, 'response_name': response_name})

    def validate_token(method):
        @wraps(method)
        def wrapper(self, *args, **kwargs):
            request: ServerRequest = args[0]
            if request.validate_token(self._server.token_key):
                return method(self, *args, **kwargs)
            else: 
                return ServerResponse("error", RESPONSE_TYPES.FAILURE, "Invalid token, request denied!")
        return wrapper
    
    @RESPONSE_REGISTRY.register("request_token_refresh")
    @validate_token
    def _refresh_token(self, request: ServerRequest):
        try:
            return ServerResponse(request.get_response_name(), RESPONSE_TYPES.NEW_TOKEN, "Token osvježen.", self._server.generate_token())
        except Exception as e:
            Logger.log("ServerError: Error while processing request: " + str(e).capitalize())
            return ServerResponse("error", RESPONSE_TYPES.FAILURE, "Greška prilikon izdavanja novok tokena.")

    #READ request types
    @RESPONSE_REGISTRY.register("request_login")
    def authenticate_user(self, request: ServerRequest):
        content: dict = request.get_content()
        work_id = content.get("username")
        password = content.get("password")

        if self._server.wait_for_database(request.get_type()):
            return ServerResponse("error", RESPONSE_TYPES.FAILURE, "Request timed out due to internal server error or traffick.")
        try:
            failure, result = AccountModel(self._server.db).get_user(work_id, password)
            if failure:
                return ServerResponse("error", RESPONSE_TYPES.FAILURE, result)
            else:
                return ServerResponse(request.get_response_name(), RESPONSE_TYPES.SUCCESS, result, self._server.generate_token())
        except Exception as e:
            print(f"Server error: {e}\n>")
            Logger.log("ServerError: Error while processing request: " + str(e).capitalize())
            return ServerResponse("error", RESPONSE_TYPES.FAILURE, "Greška prilikom verificiranja prijave.")
    
    #MAIN CONTROLLER REQUESTS
    @RESPONSE_REGISTRY.register("request_patient_charts")
    @validate_token
    def get_charts(self, request: ServerRequest):
        if self._server.wait_for_database(request.get_type()):
            return ServerResponse("error", RESPONSE_TYPES.FAILURE, "Request timed out due to internal server error or traffick.")
        try:
            result = PatientModel(self._server.db).get_patient_charts(request.get_content())
            if result:
                return ServerResponse(request.get_response_name(), RESPONSE_TYPES.SUCCESS, result)
            message = "Pacijent sa datim parametrima ne postoji."
            return ServerResponse("error", RESPONSE_TYPES.FAILURE, message)
        except Exception as e:
            message = "Greška prilikom pribavljanja kartona."
            return ServerResponse("error", RESPONSE_TYPES.FAILURE, message)
    
    @RESPONSE_REGISTRY.register("request_patient")
    @validate_token
    def get_patient(self, request: ServerRequest):
        if self._server.wait_for_database(request.get_type()):
            return ServerResponse("error", RESPONSE_TYPES.FAILURE, "Request timed out due to internal server error or traffick.")
        try:
            content: dict = request.get_content()
            chart_num = content.get("chart_num")
            patient = PatientModel(self._server.db).get_patient(chart_num)
            if patient:
                return ServerResponse(request.get_response_name(), RESPONSE_TYPES.SUCCESS, patient)
            message = "Pacijent ne postoji."
            return ServerResponse("error", RESPONSE_TYPES.FAILURE, message)
        except Exception as e:
            print(f"Server: Fetching error \n {e} \n>")
            message = "Greška prilikom pribavljanja podataka o pacijentu."
            return ServerResponse("error", RESPONSE_TYPES.FAILURE, message)
        
    @RESPONSE_REGISTRY.register("request_diagnosis")
    @validate_token
    def get_diagnosis(self, request: ServerRequest):
        if self._server.wait_for_database(request.get_type()):
            return ServerResponse("error", RESPONSE_TYPES.FAILURE, "Request timed out due to internal server error or traffick.")
        try:
            checkup_num = request.get_content().get("checkup_num")
            diagnosis = PatientModel(self._server.db).get_diagnosis(checkup_num)
            if diagnosis:
                data = request.get_content()
                data["diagnosis"] = diagnosis
                return ServerResponse(request.get_response_name(), RESPONSE_TYPES.SUCCESS, data)
            message = "Greška prilikom dobavljanja dijagnoze1."
            return ServerResponse("error", RESPONSE_TYPES.FAILURE, message)
        except Exception as e:
            Logger.log(f"Server error: {e}")
            message = "Greška prilikom dobavljanja dijagnoze2."
            return ServerResponse("error", RESPONSE_TYPES.FAILURE, message)
    
    @RESPONSE_REGISTRY.register("request_appointments")
    @validate_token
    def get_appointments(self, request: ServerRequest):
        if self._server.wait_for_database(request.get_type()):
            return ServerResponse("error", RESPONSE_TYPES.FAILURE, "Request timed out due to internal server error or traffick.")
        try:
            search_params = request.get_content()
            appointments = AppointmentModel(self._server.db).get_appointments(search_params)
            if appointments:
                return ServerResponse(request.get_response_name(), RESPONSE_TYPES.SUCCESS, appointments)
            message = "Nema termina ili nema sa zadatim parametrima."
            return ServerResponse("error", RESPONSE_TYPES.FAILURE, message)
        except Exception as e:
            Logger.log(f"Server error: {e}")
            print(f"Server error: {e}\n>")
            message = "Greška prilikom dobavljanja termina2."
            return ServerResponse("error", RESPONSE_TYPES.FAILURE, message)
    
    @RESPONSE_REGISTRY.register("request_rooms")
    @validate_token
    def get_rooms(self, request: ServerRequest):
        if self._server.wait_for_database(request.get_type()):
            return ServerResponse("error", RESPONSE_TYPES.FAILURE, "Request timed out due to internal server error or traffick.")
        try:
            rooms = AppointmentModel(self._server.db).get_rooms()
            if rooms:
                return ServerResponse(request.get_response_name(), RESPONSE_TYPES.SUCCESS, rooms)
            return ServerResponse("error", RESPONSE_TYPES.FAILURE, "Greška prilikom dobavljanja soba.")
        except Exception as e:
            Logger.log(f"Server error: {e}")
            print(f"Server error: {e}\n>")
            return ServerResponse("error", RESPONSE_TYPES.FAILURE, "Greška prilikom dobavljanja soba.")
    

    #UPDATE request types
    @RESPONSE_REGISTRY.register("enter_diagnosis")
    @validate_token
    def save_diagnosis(self, request: ServerRequest):
        if self._server.wait_for_database(request.get_type()):
            return ServerResponse("error", RESPONSE_TYPES.FAILURE, "Request timed out due to internal server error or traffick.")
        try:
            self._server.lock_database()
            content: dict = request.get_content()
            failure, message = PatientModel(self._server.db).enter_diagnosis(content)
            if failure:
                return ServerResponse("error", RESPONSE_TYPES.FAILURE, "Broj kartona ne postoji.")
            else:
                return ServerResponse(request.get_response_name(), RESPONSE_TYPES.SUCCESS, {'message': message, 'chart_num': content.get("chart_num")})
        except Exception as e:
            print(f"Server error: {e}\n>")
            Logger.log(f"Server error: {e}")
            return ServerResponse("error", RESPONSE_TYPES.FAILURE, "Greška prilikom unošenja dijagnoze2.")
    
    @RESPONSE_REGISTRY.register("make_chart")
    @validate_token
    def create_chart(self, request: ServerRequest):
        if self._server.wait_for_database(request.get_type()):
            return ServerResponse("error", RESPONSE_TYPES.FAILURE, "Request timed out due to internal server error or traffick.")
        try:
            self._server.lock_database()
            chart_num = PatientModel(self._server.db).create_patient_chart(request.get_content())
            if chart_num:
                return ServerResponse(request.get_response_name(), RESPONSE_TYPES.SUCCESS, f"Karton uspješno napravljen pod brojem {chart_num}.")
            return ServerResponse("error", RESPONSE_TYPES.FAILURE, "Greška prilikom pravljenja kartona.")
        except Exception as e:
            Logger.log(f"Server error: {e}")
            return ServerResponse("error", RESPONSE_TYPES.FAILURE, "Greška prilikom pravljenja kartona.")
    
    @RESPONSE_REGISTRY.register("make_appointment")
    @validate_token
    def save_appointment(self, request: ServerRequest):
        if self._server.wait_for_database(request.get_type()):
            return ServerResponse("error", RESPONSE_TYPES.FAILURE, "Request timed out due to internal server error or traffick.")
        try:
            self._server.lock_database()
            result = AppointmentModel(self._server.db).save_appointment(request.get_content())
            if result:
                return ServerResponse(request.get_response_name(), RESPONSE_TYPES.SUCCESS, f"Termin uspješno spremljen.")
            return ServerResponse("error", RESPONSE_TYPES.FAILURE, "Greška prilikom spremanja termina1.")
        except Exception as e:
            print(f"Server error: {e}")
            return ServerResponse("error", RESPONSE_TYPES.FAILURE, "Greška prilikom spremanja termina2.")
    
    @RESPONSE_REGISTRY.register("mark_appointment_status")
    @validate_token
    def mark_appointment_status(self, request: ServerRequest):
        if self._server.wait_for_database(request.get_type()):
            return ServerResponse("error", RESPONSE_TYPES.FAILURE, "Request timed out due to internal server error or traffick.")
        try:
            self._server.lock_database()
            content = request.get_content()
            appointment_id = content.get("appointment_id")
            status = content.get("status")
            failure, message = AppointmentModel(self._server.db).mark_appointment_status(appointment_id, status)
            if failure:
                return ServerResponse("error", RESPONSE_TYPES.FAILURE, message)
            else:
                return ServerResponse(request.get_response_name(), RESPONSE_TYPES.SUCCESS, message)
        except Exception as e:
            print(f"Server error: {e}")
            return ServerResponse("error", RESPONSE_TYPES.FAILURE, "Greška prilikom označavanja termina.")
    
    @RESPONSE_REGISTRY.register("check_in_room")
    @validate_token
    def check_in_room(self, request: ServerRequest):
        if self._server.wait_for_database(request.get_type()):
            return ServerResponse("error", RESPONSE_TYPES.FAILURE, "Request timed out due to internal server error or traffick.")
        try:
            self._server.lock_database()
            failure, message = AppointmentModel(self._server.db).check_in_room(request.get_content())
            if failure:
                return ServerResponse("error", RESPONSE_TYPES.FAILURE, message)
            else:
                return ServerResponse(request.get_response_name(), RESPONSE_TYPES.SUCCESS, message)      
        except Exception as e:
            print(f"Server error: {e}")
            return ServerResponse("error", RESPONSE_TYPES.FAILURE, "Greška prilikom rezervisanja sobe2.")
    
    @RESPONSE_REGISTRY.register("check_out_patient")
    @validate_token
    def check_out_patient(self, request: ServerRequest):
        if self._server.wait_for_database(request.get_type()):
            return ServerResponse("error", RESPONSE_TYPES.FAILURE, "Request timed out due to internal server error or traffick.")
        try:
            self._server.lock_database()
            content = request.get_content()
            failure, message = AppointmentModel(self._server.db).check_out_patient(content)
            if failure:
                return ServerResponse("error", RESPONSE_TYPES.FAILURE, message)
            else:
                return ServerResponse(request.get_response_name(), RESPONSE_TYPES.SUCCESS, message)
        except Exception as e:
            print(f"Server error: {e}")
            return ServerResponse("error", RESPONSE_TYPES.FAILURE, "Greška prilikom odjavljivanja pacijenta2.")

    @RESPONSE_REGISTRY.register("make_user_account")
    @validate_token
    def make_user_account(self, request: ServerRequest):
        if self._server.wait_for_database(request.get_type()):
            return ServerResponse("error", RESPONSE_TYPES.FAILURE, "Request timed out due to internal server error or traffick.")
        try:
            self._server.lock_database()
            content = request.get_content()
            failure, message = AccountModel(self._server.db).make_account(content)
            if failure:
                return ServerResponse("error", RESPONSE_TYPES.FAILURE, message)
            else:
                return ServerResponse(request.get_response_name(), RESPONSE_TYPES.SUCCESS, message)
        except Exception as e:
            print(f"Server error: {e}")
            return ServerResponse("error", RESPONSE_TYPES.FAILURE, "Greška prilikom pravljenja korisničkog računa.")
