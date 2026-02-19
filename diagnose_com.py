#!/usr/bin/env python3
"""Diagnose COM3 port access issues."""

import serial
import serial.tools.list_ports as ports
import ctypes
import sys
from pathlib import Path

def check_admin():
    """Check if running as administrator."""
    try:
        is_admin = ctypes.windll.shell32.IsUserAnAdmin()
        return is_admin
    except:
        return False

def list_ports_verbose():
    """List all serial ports with details."""
    print("\n=== AVAILABLE SERIAL PORTS ===")
    port_list = list(ports.comports())
    if not port_list:
        print("No ports found!")
        return
    
    for p in port_list:
        print(f"  {p.device}")
        print(f"    Description: {p.description}")
        print(f"    HWID: {p.hwid}")
        print()

def try_open_com(port="COM3", baud=9600):
    """Try opening the port with detailed error info."""
    print(f"\n=== ATTEMPTING TO OPEN {port} ===")
    print(f"Administrator: {'YES' if check_admin() else 'NO'}")
    print(f"Baud rate: {baud}")
    
    try:
        ser = serial.Serial(port, baud, timeout=1)
        print(f"✓ SUCCESS: Opened {port}")
        print(f"  Is open: {ser.is_open}")
        print(f"  Port name: {ser.name}")
        ser.close()
        return True
    except serial.SerialException as e:
        print(f"✗ SERIALEXCEPTION: {e}")
        return False
    except PermissionError as e:
        print(f"✗ PERMISSIONERROR: {e}")
        print("  Likely cause: Port is locked by another process")
        return False
    except Exception as e:
        print(f"✗ UNEXPECTED ERROR ({type(e).__name__}): {e}")
        return False

def find_port_owner():
    """Try to find what's holding the port (Windows specific)."""
    print("\n=== CHECKING PORT OWNERSHIP ===")
    try:
        import subprocess
        result = subprocess.run(
            ["tasklist", "/v"], 
            capture_output=True, 
            text=True,
            timeout=5
        )
        # Look for serial/USB related processes
        keywords = ["serialwin32", "ArduinoIDE", "PuTTY", "Putty", "termite", "serial"]
        for line in result.stdout.split('\n'):
            for kw in keywords:
                if kw.lower() in line.lower():
                    print(f"  Found: {line.strip()}")
                    break
        print("  (Run 'tasklist /v' manually for full list)")
    except Exception as e:
        print(f"  Could not check: {e}")

def main():
    print("COM PORT DIAGNOSTIC TOOL")
    print("=" * 50)
    
    # Step 1: List ports
    list_ports_verbose()
    
    # Step 2: Check admin
    if not check_admin():
        print("⚠ NOT RUNNING AS ADMINISTRATOR")
        print("  Some operations may fail. Consider re-running elevated.")
    
    # Step 3: Try opening COM3
    success = try_open_com("COM3", 9600)
    
    # Step 4: Check port ownership
    find_port_owner()
    
    # Step 5: Recommendations
    print("\n=== RECOMMENDATIONS ===")
    if not success:
        print("1. Close all serial monitor applications:")
        print("   - Arduino IDE Serial Monitor")
        print("   - PuTTY / Putty")
        print("   - VS Code Serial extensions")
        print("   - Any other terminal emulator")
        print("2. Restart the microcontroller:")
        print("   - Unplug USB cable")
        print("   - Wait 5 seconds")
        print("   - Plug back in")
        print("3. Try a different USB port")
        print("4. Check Device Manager for driver issues")
        print("5. Reinstall CH340 driver from vendor")
    else:
        print("✓ COM3 is accessible!")
        print("  The Flask app should be able to connect.")
    
    print("\n" + "=" * 50)
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())
