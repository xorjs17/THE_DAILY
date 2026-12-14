import sys
import platform
from datetime import datetime, timezone

print("=" * 50)
print("THE DAILY. - Python Environment Test")
print("=" * 50)

print("Python version:", sys.version)
print("Operating system:", platform.system())
print("CPU architecture:", platform.machine())
print("Execution time:", datetime.now(timezone.utc))

print("-" * 50)

numbers = [10, 20, 30, 40, 50]
total = sum(numbers)

print("Test numbers:", numbers)
print("Calculation result:", total)

assert total == 150

print("-" * 50)
print("THE DAILY. Python Test Successful!")
