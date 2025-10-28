import cantools as dbc
import can
import carla
import logging
import signal
import sys
import os

# Configuration
DBC_PATH = '/home/conecta2030/Downloads/Documents/Fiat-Toro/P226MCA_C-CAN1 [07340]_3A_R2.dbc'


# CARLA_IP = os.getenv('CARLA_IP', 'localhost')
# CARLA_PORT = int(os.getenv('CARLA_PORT', 2000))

# Logging setup
logging.basicConfig(level=logging.WARNING)

def load_dbc(dbc_path):
    # Car data dictionary for storing relevant CAN signals
    car_data = {
        "SteeringWheelAngle":   None,  # GE         .
        "GasPedalPosition":     None,  # ENGINE1    .
        "ThrottlePosition":     None,  # ENGINE2    .
        "VehicleSpeedVSOSig":   None,  # BRAKE1     .
        "BrkPrss_Two":          None,  # BRAKE10    ..
    }


    # Load the DBC file
    car_dbc = dbc.db.load_file(dbc_path)

    # Retrieve messages for the relevant signals
    car_ge = car_dbc.get_message_by_name('GE')
    car_engine1 = car_dbc.get_message_by_name('ENGINE1')
    car_engine2 = car_dbc.get_message_by_name('ENGINE2')
    car_brake1  = car_dbc.get_message_by_name('BRAKE1')
    car_brake10 = car_dbc.get_message_by_name('BRAKE10')

    # Initialize CAN bus on 'can0' interface
    can_bus = can.Bus(channel='can0', interface='socketcan')

    # Set filters to only listen to relevant CAN messages
    can_bus.set_filters([
        {"can_id": car_ge.frame_id, "can_mask": 0xFFF},
        {"can_id": car_engine1.frame_id, "can_mask": 0xFFF},
        {"can_id": car_engine2.frame_id, "can_mask": 0xFFF},
        {"can_id": car_brake1.frame_id, "can_mask": 0xFFF},
        {"can_id": car_brake10.frame_id, "can_mask": 0xFFF},
    ])

    return can_bus, car_data, car_ge, car_engine1, car_engine2, car_brake1, car_brake10,

def get_can_data(can_bus, car_data, car_ge, car_engine1, car_engine2, car_brake1, car_brake10):
    try:
        while True:
            can_msg = can_bus.recv(timeout=0)  # Non-blocking call
            if can_msg is None:
                break  # Exit if no more messages are available

            # Decode GE message for steering angle
            if can_msg.arbitration_id == car_ge.frame_id:
                car_ge_received = car_ge.decode(can_msg.data)
                car_data["LWSAngle"] = car_ge_received.get("LwsAngle")
                # print("SteeringWheelAngle -> " + str(car_data["SteeringWheelAngle"])),  

            # Decode ENGINE1 message for throttle position
            if can_msg.arbitration_id == car_engine1.frame_id:
                car_engine1_received = car_engine1.decode(can_msg.data)
                car_data["GasPedalPosition"] = car_engine1_received.get("GasPedalPosition")
                # print("TGasPedalPosition -> " + str(car_data["GasPedalPosition"])),

            # Decode ENGINE2 message for throttle position
            if can_msg.arbitration_id == car_engine2.frame_id:
                car_engine2_received = car_engine2.decode(can_msg.data)
                car_data["ThrottlePosition"] = car_engine2_received.get("ThrottlePosition")
                # print("Throttle Position -> " + str(car_data["ThrottlePosition"])),

            # Decode BRAKE1 message for throttle position
            if can_msg.arbitration_id == car_brake1.frame_id:
                car_brake1_received = car_brake1.decode(can_msg.data)
                car_data["VehicleSpeedVSOSig"] = car_brake1_received.get("VehicleSpeedVSOSig")
                # print("VehicleSpeedVSOSig -> " + str(car_data["VehicleSpeedVSOSig"])),    

            # Decode BRAKE10 message for throttle position
            if can_msg.arbitration_id == car_brake10.frame_id:
                car_brake10_received = car_brake10.decode(can_msg.data)
                car_data["BrkPrss_Two"] = car_brake10_received.get("BrkPrss_Two")
                print("BrkPrss_Two -> " + str(car_data["BrkPrss_Two"])),        
            print("Passei!")
           

    except Exception as e:
        logging.error(f"Error receiving CAN data: {e}")

    return car_data

def validate_data(car_data):
    required_keys = [
        "LWSAngle","GasPedalPosition",
        "ThrottlePosition", "VehicleSpeedVSOSig", "BrkPrss_Two",
    ]

    missing_keys = [key for key in required_keys if car_data.get(key) is None]

    if missing_keys:
        print(f"Missing keys: {', '.join(missing_keys)}")
        return False

    return True

# def apply_data_to_carla(car_data):
#     try:
#         client = carla.Client(CARLA_IP, CARLA_PORT)
#         client.set_timeout(10.0)
#         world = client.get_world()

#         vehicle = world.get_actors().filter('vehicle.*')[0]

#         control = carla.VehicleControl()

#         # Normalize steering wheel angle from -500 to +500 to -1.0 to +1.0
#         control.steer = -(car_data.get("SteeringWheelAngle", 0.0) / 500.0)

#         # Apply throttle based on ThrottlePosition signal (in percentage)
#         control.throttle = car_data.get("ThrottlePosition", 0.0) / 255.0

#         # Apply brake pressure from HSA_BrkPrss (0 to 255 scale)
#         control.brake = car_data.get("HSA_BrkPrss", 0.0) / 255.0

#         vehicle.apply_control(control)

#         # Set high beam state
#         high_beam_sts = car_data.get("HighBeamSts", 0)
#         print(high_beam_sts)
#         if high_beam_sts == 1:
#             vehicle.set_light_state(carla.VehicleLightState(carla.VehicleLightState.HighBeam))
#         else:
#             vehicle.set_light_state(carla.VehicleLightState(carla.VehicleLightState.NONE))


#     except Exception as e:
#         logging.error(f"Error applying data to CARLA: {e}")

def signal_handler(sig, frame):
    print('Exiting gracefully...')
    sys.exit(0)

signal.signal(signal.SIGINT, signal_handler)

if __name__ == '__main__':
    can_bus, car_data, car_ge, car_engine1, car_engine2, car_brake1, car_brake10 = load_dbc(DBC_PATH)

    while True:
        car_data = get_can_data(can_bus, car_data, car_ge, car_engine1,car_engine2, car_brake1, car_brake10)
        print(car_data)
        #if validate_data(car_data):
        # apply_data_to_carla(car_data)
