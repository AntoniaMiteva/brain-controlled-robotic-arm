import time
import serial
import threading
from cortex import Cortex

COM_PORT = 'COM6'
BAUD_RATE = 9600

class LeftServoController:
    def __init__(self, client_id, client_secret, profile_name, port=COM_PORT):
        # Emotiv Cortex
        self.cortex = Cortex(client_id, client_secret, debug_mode=False)
        self.profile_name = profile_name
        self.session_created = False
        self.profile_loaded = False

        # Serial port for Arduino communication
        self.ser = serial.Serial(port, BAUD_RATE, timeout=1)
        time.sleep(2)  # Изчакваме Arduino да се рестартира

        # Bind Cortex Events
        self.cortex.bind(create_session_done=self.on_create_session_done)
        self.cortex.bind(load_unload_profile_done=self.on_load_unload_profile_done)
        self.cortex.bind(new_com_data=self.on_new_com_data)
        self.cortex.bind(inform_error=self.on_inform_error)
        self.cortex.set_wanted_profile(profile_name)

    def on_create_session_done(self, session_id, **kwargs):
        print(f"Session created: {session_id}")
        self.session_created = True
        self.cortex.setup_profile(self.profile_name, 'load')

    def on_load_unload_profile_done(self, isLoaded, **kwargs):
        if isLoaded:
            print(f"Profile '{self.profile_name}' loaded successfully")
            self.profile_loaded = True
            self.cortex.set_mental_command_active_action(['left', 'neutral'])
            self.cortex.sub_request(['com'])
        else:
            print(f"Profile '{self.profile_name}' unloaded")
            self.profile_loaded = False

    def on_new_com_data(self, data, **kwargs):
        action = data['action']
        power = data['power']

        if action == 'left' and power > 0.5:
            print(f"LEFT DETECTED! Power: {power:.2f}")
            self.send_command('1')  # Изпращаме команда '1' - свиване
        elif action == 'neutral':
            print(f"NEUTRAL DETECTED! Power: {power:.2f}")
            self.send_command('0')  # Изпращаме команда '0' - отваряне
        else:
            print(f"Command detected: {action} (Power: {power:.2f})")

    def send_command(self, cmd):
        if self.ser.is_open:
            self.ser.write(cmd.encode())
            # Можеш да добавиш четене на отговор от Arduino ако искаш:
            # response = self.ser.readline().decode().strip()
            # print("Arduino:", response)
            print(f"Sent command to Arduino: {cmd}")
        else:
            print("Serial port is not open!")

    def on_inform_error(self, error_data, **kwargs):
        print(f"Error: {error_data}")

    def start(self):
        print("Starting Emotiv detection and Arduino serial control...")
        cortex_thread = threading.Thread(target=self.cortex.open)
        cortex_thread.daemon = True
        cortex_thread.start()

        while not self.session_created or not self.profile_loaded:
            time.sleep(0.1)

        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("Exiting...")
            self.cortex.close()
            self.ser.close()

def main():
    CLIENT_ID = "LgrIdVl1LH37tZVVdOjVOGkKt9LZWWNj40BFHEGw"
    CLIENT_SECRET = "LiY8e0taDbwYS9mofiWgJAbIUVi1xE8YVAVzED6WOqBn1au3vBqxPVkWQwfDuZqKRj3dInEA4WISpPNde1WBkaEwobmpVaYavhBx1bK0jk8MpUHUt2oXWikJetrRaH8L"
    PROFILE_NAME = "georgi"

    controller = LeftServoController(CLIENT_ID, CLIENT_SECRET, PROFILE_NAME)
    controller.start()

if __name__ == "__main__":
    main()
