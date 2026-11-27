# WSGI entry point for PythonAnywhere (free "Beginner" account, no card).
#
# On PythonAnywhere, paste the contents of this file into:
#   /var/www/<username>_pythonanywhere_com_wsgi.py
# (replace <username> with the real PythonAnywhere username, twice below).
#
# Web tab settings that go with it:
#   Source code:      /home/<username>/kdp-studio-web
#   Working directory: /home/<username>/kdp-studio-web
#   Virtualenv:        /home/<username>/kdp-studio-web/venv
#   Python version:    3.11 or newer
# Static files (optional, Flask also serves them itself):
#   URL /static/  ->  Directory /home/<username>/kdp-studio-web/static
import sys

sys.path.insert(0, '/home/<username>/kdp-studio-web')

from app import app as application
