# Learning exercise: computing throughput safely.
# Run from the project root:  python practice/metrics_practice.py
#
# Fix: the final print used to sit outside the else block, so it ran every
# time, even when the duration was valid. It is now indented into the else.

tokens = 100
duration = 3

if duration > 0:
    throughput = tokens / duration
    print(f"Throughput: {throughput:.2f} tokens/second")

else:
    print("Invalid generation duration")
    print("Duration must be greater than zero.")
