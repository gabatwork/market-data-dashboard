"""Settings for gunicorn. Override any of them on its command line."""

# Only this machine. A container has to pass --bind 0.0.0.0:8050.
bind = "127.0.0.1:8050"

# Load the prices once, before starting workers: they share the memory, and bad data stops startup.
preload_app = True

# Run more copies of the container for more capacity, rather than more workers in each.
workers = 2
threads = 4

accesslog = "-"  # Standard output

# An admin socket that gunicorn otherwise creates in the home directory.
control_socket_disable = True
