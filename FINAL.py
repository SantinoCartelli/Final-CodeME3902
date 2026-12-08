
from machine import Pin, PWM
from hx711 import HX711
from scales import Scales
import utime

# --------------------------------
# PIN ASSIGNMENTS
# --------------------------------

# HX711 Load Cell
DAT = Pin(0, Pin.IN)
SCK = Pin(1, Pin.OUT)

adc = Scales(DAT, SCK)
adc.channel = HX711.CHANNEL_A_128

# Ultrasonic Sensor
trigger_pin = Pin(14, Pin.OUT)
echo_pin = Pin(15, Pin.IN)

# Servo Motor
servo = PWM(Pin(2))
servo.freq(50)

# LEDs
green_led = Pin(16, Pin.OUT)
yellow_led = Pin(17, Pin.OUT)
red_led = Pin(18, Pin.OUT)

# --------------------------------
# CONSTANTS
# --------------------------------

SPEED_OF_SOUND = 34030  # cm/s
DETECTION_DISTANCE = 35  # cm

# Servo angles
CLOSED_ANGLE = 0
OPEN_ANGLE = 90

# Weight thresholds (grams)
LOW_WEIGHT = 10000
MEDIUM_WEIGHT = 50000

# Weight calibration
WEIGHT_FACTOR = 2.2251
WEIGHT_OFFSET = -1.052

# --------------------------------
# TARE LOAD CELL
# --------------------------------

print("Taring load cell...")
utime.sleep(2)

tare = adc.read()

print("Load cell ready!")

# --------------------------------
# SERVO CONTROL
# --------------------------------

def move_servo(angle):

    # Convert angle into pulse width
    pulse_us = 500 + (angle / 180) * 2000

    # Convert pulse width to 16-bit PWM duty
    duty = int((pulse_us / 20000) * 65535)

    servo.duty_u16(duty)


# Start with garbage can closed
move_servo(CLOSED_ANGLE)


# --------------------------------
# ULTRASONIC SENSOR
# --------------------------------

def get_distance():

    # Send trigger pulse
    trigger_pin.value(0)
    utime.sleep_us(2)

    trigger_pin.value(1)
    utime.sleep_us(10)
    trigger_pin.value(0)

    # Wait for echo to go HIGH
    timeout = utime.ticks_us()

    while echo_pin.value() == 0:

        if utime.ticks_diff(utime.ticks_us(), timeout) > 30000:
            return None

    # Record start time
    start_time = utime.ticks_us()

    # Wait for echo to go LOW
    while echo_pin.value() == 1:

        if utime.ticks_diff(utime.ticks_us(), start_time) > 30000:
            return None

    # Record stop time
    stop_time = utime.ticks_us()

    # Calculate elapsed time
    time_passed = utime.ticks_diff(stop_time, start_time)

    # Calculate distance in cm
    distance = (SPEED_OF_SOUND * time_passed) / 2000000

    return distance


# --------------------------------
# WEIGHT SENSOR
# --------------------------------

def get_weight():

    raw_weight = adc.read()

    weight = WEIGHT_FACTOR * (raw_weight - tare) + WEIGHT_OFFSET

    return weight


# --------------------------------
# LED FULLNESS INDICATOR
# --------------------------------

def update_leds(weight):

    # Turn off all LEDs first
    green_led.value(0)
    yellow_led.value(0)
    red_led.value(0)

    if weight < LOW_WEIGHT:

        # Garbage can is relatively empty
        green_led.value(1)

    elif weight < MEDIUM_WEIGHT:

        # Garbage can is partially full
        yellow_led.value(1)

    else:

        # Garbage can is full
        red_led.value(1)



# --------------------------------
# MAIN PROGRAM
# --------------------------------

print("Smart Garbage Can Running!")

lid_open = False

while True:

    # Get ultrasonic distance
    distance = get_distance()

    # Get garbage weight
    weight = get_weight()

    # Update fullness LEDs
    update_leds(weight)

    # Print sensor readings
    print("------------------------")

    if distance is not None:
        print("Distance:", round(distance, 2), "cm")
    else:
        print("Distance: No reading")

    print("Weight:", round(weight, 2), "grams")

    # Check if someone is within 45 cm
    if distance is not None and distance <= DETECTION_DISTANCE:

        if not lid_open:
            print("Person detected! Opening lid.")

            move_servo(OPEN_ANGLE)
            lid_open = True

    # Close lid when person is no longer detected
    else:

        if lid_open:
            print("Person left! Closing lid.")

            move_servo(CLOSED_ANGLE)
            lid_open = False

    # Wait before next measurement
    utime.sleep_ms(100)
