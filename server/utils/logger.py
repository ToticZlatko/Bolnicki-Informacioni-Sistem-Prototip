import os
from datetime import datetime

class Logger():
    MESSAGES = []

    @staticmethod
    def get_curr_time():
        return datetime.now().strftime("%H:%M:%S")

    @staticmethod
    def log(message):
        Logger.MESSAGES.append(f"[{Logger.get_curr_time()}] {message}")

    @staticmethod
    def get_last_log(log_folder = ""):
        logs = os.listdir(log_folder)
        return len(logs)

    @staticmethod
    def save_to_file(log_name = "log", log_folder = ""):
        if len(Logger.MESSAGES) == 0: return
        try:
            i = Logger.get_last_log(log_folder)
            Logger.log("End of log.")
            with open(f"{log_folder}/{log_name}{i}.txt", "w") as log:
                for line in Logger.MESSAGES:
                    log.write(f"{line}\n")
        except Exception:
            pass
        finally:
            Logger.MESSAGES.clear()