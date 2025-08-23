#!/usr/bin/env python3
"""
Smoke test for virtual thermistor module
This script tests that the virtual thermistor module can be imported and instantiated correctly.
"""

import sys
import os
import time

# Add Klipper to path
current_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
klipper_path = os.path.join(current_dir, "klipper", "klippy")
if klipper_path not in sys.path:
    sys.path.insert(0, klipper_path)

def test_import():
    """Test that the module can be imported."""
    try:
        import extras.temperature_virtual_thermistor as vt_module
        print("✓ Module import successful")
        return vt_module
    except ImportError as e:
        print(f"✗ Module import failed: {e}")
        return None

def create_mock_config():
    """Create a mock configuration object."""
    class MockConfig:
        def __init__(self):
            self.settings = {
                'ambient': 25.0,
                'watts': 40.0,
                'tau': 15.0,
                'noise': 0.0,
                'sample_rate': 10.0,
                'heater': 'extruder'
            }

        def get_printer(self):
            return MockPrinter()

        def getfloat(self, key, default=None):
            return self.settings.get(key, default)

        def get(self, key, default=None):
            return self.settings.get(key, default)

        def get_name(self):
            return 'temperature_sensor virtual_test'

    class MockPrinter:
        def __init__(self):
            self.objects = {}
            self.event_handlers = {}

        def lookup_object(self, name):
            if name == 'mcu':
                return MockMCU()
            elif name in self.objects:
                return self.objects[name]
            else:
                raise Exception(f"Object {name} not found")

        def load_object(self, config, name):
            if name == "heaters":
                return MockHeaters()
            raise Exception(f"Cannot load object {name}")

        def register_event_handler(self, event, handler):
            self.event_handlers[event] = handler

        def get_reactor(self):
            return MockReactor()

    class MockReactor:
        def __init__(self):
            self.current_time = time.time()

        def monotonic(self):
            return time.time()

        def register_timer(self, callback, waketime):
            print(f"✓ Timer registered, will call at {waketime}")
            return "mock_timer"

    class MockHeaters:
        def __init__(self):
            self.factories = {}

        def add_sensor_factory(self, sensor_type, factory):
            self.factories[sensor_type] = factory
            print(f"✓ Sensor factory registered: {sensor_type}")

    class MockMCU:
        def estimated_print_time(self, time):
            return time

    return MockConfig()

def test_module_loading():
    """Test that the module loads and registers correctly."""
    print("Testing module loading...")

    vt_module = test_import()
    if vt_module is None:
        return False

    # Test load_config function
    try:
        config = create_mock_config()
        result = vt_module.load_config(config)
        print("✓ load_config() successful")
        return True
    except Exception as e:
        print(f"✗ load_config() failed: {e}")
        return False

def test_sensor_creation():
    """Test that a sensor can be created and works."""
    print("\nTesting sensor creation...")

    try:
        config = create_mock_config()
        vt_module = test_import()
        if vt_module is None:
            return False

        # Create sensor through factory method
        heaters = config.get_printer().load_object(config, "heaters")
        heaters.add_sensor_factory("virtual_thermistor", vt_module.VirtualThermistor)

        sensor = heaters.factories["virtual_thermistor"](config)
        print("✓ Sensor creation successful")

        # Test basic sensor methods
        temp, fault = sensor.get_temp(time.time())
        print(f"✓ get_temp() works: {temp}°C, fault: {fault}")

        status = sensor.get_status(time.time())
        print(f"✓ get_status() works: {status}")

        return True
    except Exception as e:
        print(f"✗ Sensor creation failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run all smoke tests."""
    print("Running virtual thermistor smoke tests...\n")

    all_passed = True

    # Test 1: Module loading
    if not test_module_loading():
        all_passed = False

    # Test 2: Sensor creation
    if not test_sensor_creation():
        all_passed = False

    print(f"\n{'='*50}")
    if all_passed:
        print("✓ All smoke tests passed!")
        print("The virtual thermistor module is working correctly.")
    else:
        print("✗ Some smoke tests failed.")
        print("Please check the error messages above.")

    return 0 if all_passed else 1

if __name__ == "__main__":
    exit(main())
