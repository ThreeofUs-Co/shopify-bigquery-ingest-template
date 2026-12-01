"""Runs the pipeline for every client passed in, one after another.

    python run_all.py demo another_client

Each client runs in its own process so settings never leak between clients.
One client failing doesn't stop the others, but the run is marked as failed
at the end so Google Cloud shows it (and can alert on it).
"""
import subprocess
import sys

clients = [c.strip() for arg in sys.argv[1:] for c in arg.split(",") if c.strip()]
if not clients:
    sys.exit("No clients given. Usage: python run_all.py client1 client2")

failed = []
for client in clients:
    print(f"\n========== {client} ==========", flush=True)
    result = subprocess.run([sys.executable, "main.py", "--client", client])
    if result.returncode != 0:
        print(f"!!! {client} FAILED", flush=True)
        failed.append(client)

if failed:
    sys.exit(f"Finished with failures: {', '.join(failed)}")
print("\nAll clients finished successfully.")
